import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

from app.adapters.base import BaseProviderAdapter, ProviderRequest
from app.adapters.registry import get_adapter
from app.core.config import get_settings
from app.core.state_store import load_state, save_state_section
from app.cost.budget import BudgetTracker
from app.cost.calculator import calculate_cost
from app.cost.models import PricingSnapshot
from app.evaluation.benchmark import BenchmarkRunner
from app.evaluation.dataset import default_benchmark_dataset
from app.evaluation.evaluators import EvaluationResult, evaluate_response
from app.observability.tracer import InMemoryTraceSink, ObservabilityService, TraceEvent
from app.reliability.circuit_breaker import CircuitBreaker
from app.reliability.executor import ResilientExecutor
from app.routing.adaptive import AdaptiveRouter
from app.routing.engine import RoutingEngine
from app.routing.models import ModelSpec, RoutingConstraints, RoutingDecision
from app.routing.registry import ModelRegistry
from app.schemas.api import (
    AnalyticsOverviewResponse,
    BenchmarkRunResponse,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ProviderSummary,
    RequestRecordResponse,
)


class GatewayService:
    """Orchestrates routing, resilient execution, cost accounting, and observability."""

    def __init__(
        self,
        *,
        adapter_factory: Callable[[str], BaseProviderAdapter] | None = None,
        registry: ModelRegistry | None = None,
    ) -> None:
        self.registry = registry or ModelRegistry()
        self.routing_engine = RoutingEngine(registry=self.registry)
        self.adaptive_router = AdaptiveRouter(registry=self.registry)
        self.circuit_breaker = CircuitBreaker()
        self.budget_tracker = BudgetTracker()
        self.trace_sink = InMemoryTraceSink()
        self.observability = ObservabilityService(sink=self.trace_sink)
        self._adapter_factory = adapter_factory or (lambda p: get_adapter(p, get_settings()))
        self.executor = ResilientExecutor(
            adapter_factory=self._adapter_factory,
            circuit_breaker=self.circuit_breaker,
        )
        self._requests: dict[str, RequestRecordResponse] = {}
        for item in load_state().get("requests", []):
            rec = RequestRecordResponse.model_validate(item)
            self._requests[rec.request_id] = rec
        self._evaluations: list[EvaluationResult] = []
        self._benchmarks: dict[str, BenchmarkRunResponse] = {}

    def preview_route(
        self,
        prompt: str,
        constraints: RoutingConstraints | None = None,
    ) -> RoutingDecision:
        return self.routing_engine.route(prompt, constraints=constraints)

    async def complete_chat(self, req: ChatCompletionRequest) -> ChatCompletionResponse:
        request_id = str(uuid.uuid4())
        prompt_text = "\n".join(m.content for m in req.messages)
        constraints = req.constraints or RoutingConstraints()
        if constraints.allowed_providers is None:
            settings = get_settings()
            configured = {
                p
                for p, key in (
                    ("openai", settings.openai_api_key),
                    ("gemini", settings.gemini_api_key),
                    ("anthropic", settings.anthropic_api_key),
                    ("nvidia", settings.nvidia_api_key),
                    ("groq", settings.groq_api_key),
                )
                if key
            }
            if configured:
                constraints = constraints.model_copy(update={"allowed_providers": configured})
        if getattr(req, "policy_id", None) == "adaptive-ucb1":
            decision = self.adaptive_router.route(prompt_text, constraints=constraints)
        else:
            decision = self.routing_engine.route(prompt_text, constraints=constraints)

        self.budget_tracker.check_budget(req.user_id)

        provider_req = ProviderRequest(
            model=decision.selected_model,
            messages=req.messages,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
        )
        exec_res = await self.executor.execute(
            request_id=request_id,
            base_request=provider_req,
            candidates=decision.candidate_scores,
        )
        resp = exec_res.response

        model_spec = self.registry.get_model(resp.provider, resp.model)
        snapshot = PricingSnapshot(
            version="2026-12-01",
            provider=resp.provider,
            model_id=resp.model,
            input_cost_per_1m=model_spec.input_cost_per_1m if model_spec else Decimal(0),
            output_cost_per_1m=model_spec.output_cost_per_1m if model_spec else Decimal(0),
        )
        cost_rec = calculate_cost(
            request_id=request_id,
            user_id=req.user_id,
            usage=resp.usage,
            snapshot=snapshot,
        )
        self.budget_tracker.record_cost(cost_rec)

        self.observability.record_trace(
            TraceEvent(
                request_id=request_id,
                attempt_id=exec_res.attempts[-1].attempt_id if exec_res.attempts else None,
                provider=resp.provider,
                model=resp.model,
                policy_id=decision.policy_id,
                policy_version=decision.policy_version,
                routing_explanation=decision.explanation,
                input_tokens=resp.usage.input_tokens,
                output_tokens=resp.usage.output_tokens,
                estimated_cost_usd=cost_rec.total_cost_usd,
                latency_ms=resp.latency_ms,
                fallback_used=exec_res.fallback_used,
            )
        )

        record = RequestRecordResponse(
            request_id=request_id,
            user_id=req.user_id,
            provider=resp.provider,
            model=resp.model,
            status="success",
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            estimated_cost_usd=cost_rec.total_cost_usd,
            latency_ms=resp.latency_ms,
            fallback_used=exec_res.fallback_used,
            routing_decision=decision,
            attempts=exec_res.attempts,
            created_at=datetime.now(UTC),
        )
        self._requests[request_id] = record
        save_state_section(
            "requests",
            [r.model_dump(mode="json") for r in self._requests.values()],
        )

        # Feed observed execution outcome back into AdaptiveRouter
        latency_score = max(0.0, 1.0 - min(resp.latency_ms, 5000.0) / 5000.0)
        cost_score = max(0.0, 1.0 - min(float(cost_rec.total_cost_usd), 0.05) / 0.05)
        reward = 0.5 + 0.25 * latency_score + 0.25 * cost_score
        self.adaptive_router.record_outcome(
            task_category=decision.task_category,
            complexity_score=decision.complexity_score,
            provider=resp.provider,
            model_id=resp.model,
            reward=reward,
        )

        return ChatCompletionResponse(
            request_id=request_id,
            provider=resp.provider,
            model=resp.model,
            content=resp.content,
            finish_reason=resp.finish_reason,
            usage=resp.usage,
            estimated_cost_usd=cost_rec.total_cost_usd,
            latency_ms=resp.latency_ms,
            fallback_used=exec_res.fallback_used,
            routing_decision=decision,
            attempts=exec_res.attempts,
        )

    def list_models(self) -> list[ModelSpec]:
        return self.registry.list_models()

    def list_providers(self) -> list[ProviderSummary]:
        grouped: dict[str, list[ModelSpec]] = {}
        for m in self.registry.list_models():
            grouped.setdefault(m.provider, []).append(m)
        return [
            ProviderSummary(
                name=name,
                models_count=len(models),
                healthy_models_count=sum(1 for m in models if m.healthy and m.enabled),
            )
            for name, models in grouped.items()
        ]

    def list_requests(self, limit: int = 50, offset: int = 0) -> list[RequestRecordResponse]:
        items = list(self._requests.values())
        items.reverse()
        return items[offset : offset + limit]

    def get_request(self, request_id: str) -> RequestRecordResponse | None:
        return self._requests.get(request_id)

    def analytics_overview(self) -> AnalyticsOverviewResponse:
        items = list(self._requests.values())
        total = len(items)
        if total == 0:
            return AnalyticsOverviewResponse(
                total_requests=0,
                total_cost_usd=Decimal(0),
                avg_latency_ms=0.0,
                success_rate=0.0,
                fallback_rate=0.0,
            )
        total_cost = sum((r.estimated_cost_usd for r in items), Decimal(0))
        avg_lat = sum(r.latency_ms for r in items) / total
        success_rate = sum(1 for r in items if r.status == "success") / total
        fallback_rate = sum(1 for r in items if r.fallback_used) / total
        return AnalyticsOverviewResponse(
            total_requests=total,
            total_cost_usd=total_cost,
            avg_latency_ms=round(avg_lat, 2),
            success_rate=round(success_rate, 4),
            fallback_rate=round(fallback_rate, 4),
        )

    def run_evaluation(self, item_id: str, response_content: str) -> EvaluationResult | None:
        dataset = default_benchmark_dataset()
        item = next((i for i in dataset.items if i.item_id == item_id), None)
        if item is None:
            return None
        res = evaluate_response(item, response_content)
        self._evaluations.append(res)
        return res

    def list_evaluations(self) -> list[EvaluationResult]:
        return list(self._evaluations)

    async def run_benchmark(
        self,
        *,
        baseline_provider: str,
        baseline_model: str,
    ) -> BenchmarkRunResponse:
        dataset = default_benchmark_dataset()
        settings = get_settings()
        configured = {
            p
            for p, key in (
                ("openai", settings.openai_api_key),
                ("gemini", settings.gemini_api_key),
                ("anthropic", settings.anthropic_api_key),
                ("nvidia", settings.nvidia_api_key),
                ("groq", settings.groq_api_key),
            )
            if key
        }
        if configured and baseline_provider not in configured:
            first_provider = next(iter(configured))
            first_model = next(
                (m.model_id for m in self.registry.list_models() if m.provider == first_provider),
                baseline_model,
            )
            baseline_provider = first_provider
            baseline_model = first_model

        snapshots = {
            (m.provider, m.model_id): PricingSnapshot(
                version="2026-12-01",
                provider=m.provider,
                model_id=m.model_id,
                input_cost_per_1m=m.input_cost_per_1m,
                output_cost_per_1m=m.output_cost_per_1m,
            )
            for m in self.registry.list_models()
        }
        runner = BenchmarkRunner(
            adapter_factory=self._adapter_factory,
            pricing_snapshots=snapshots,
        )
        baseline = await runner.run_static_baseline(
            dataset=dataset,
            provider=baseline_provider,
            model_id=baseline_model,
        )
        active_constraints = RoutingConstraints(allowed_providers=configured) if configured else None
        routed = await runner.run_routing_policy(
            dataset=dataset,
            engine=self.routing_engine,
            constraints=active_constraints,
        )
        adaptive = await runner.run_adaptive_policy(
            dataset=dataset,
            router=AdaptiveRouter(registry=self.registry),
            constraints=active_constraints,
        )
        run_id = str(uuid.uuid4())
        result = BenchmarkRunResponse(
            benchmark_run_id=run_id,
            baseline=baseline,
            routed=routed,
            adaptive=adaptive,
        )
        self._benchmarks[run_id] = result
        return result

    def get_benchmark(self, benchmark_run_id: str) -> BenchmarkRunResponse | None:
        return self._benchmarks.get(benchmark_run_id)
