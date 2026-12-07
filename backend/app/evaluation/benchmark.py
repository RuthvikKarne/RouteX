import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.adapters.base import (
    BaseProviderAdapter,
    ChatMessage,
    ProviderError,
    ProviderRequest,
)
from app.cost.calculator import calculate_cost
from app.cost.models import PricingSnapshot
from app.evaluation.dataset import BenchmarkDataset
from app.evaluation.evaluators import evaluate_response
from app.routing.adaptive import AdaptiveRouter, compute_reward
from app.routing.engine import RoutingEngine
from app.routing.models import RoutingConstraints


class PolicyBenchmarkSummary(BaseModel):
    """Aggregated benchmark metrics for one policy or static baseline."""

    run_id: str
    policy_name: str
    dataset_name: str
    dataset_version: str
    sample_size: int
    failures: int
    pass_rate: float
    avg_quality_score: float
    avg_latency_ms: float
    total_cost_usd: Decimal
    successful_requests: int = 0
    priced_requests: int = 0
    pricing_coverage: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BenchmarkRunner:
    """Runs reproducible comparisons between static, deterministic, and adaptive policies."""

    def __init__(
        self,
        *,
        adapter_factory: Callable[[str], BaseProviderAdapter],
        pricing_snapshots: dict[tuple[str, str], PricingSnapshot],
    ) -> None:
        self._adapter_factory = adapter_factory
        self._pricing_snapshots = pricing_snapshots

    async def run_static_baseline(
        self, *, dataset: BenchmarkDataset, provider: str, model_id: str
    ) -> PolicyBenchmarkSummary:
        return await self._execute_run(
            policy_name=f"static:{provider}/{model_id}",
            dataset=dataset,
            selector=lambda _: (provider, model_id),
        )

    async def run_routing_policy(
        self,
        *,
        dataset: BenchmarkDataset,
        engine: RoutingEngine,
        policy_name: str = "rule-based",
        constraints: RoutingConstraints | None = None,
    ) -> PolicyBenchmarkSummary:
        def selector(prompt: str) -> tuple[str, str]:
            decision = engine.route(prompt, constraints=constraints)
            return decision.selected_provider, decision.selected_model

        return await self._execute_run(
            policy_name=policy_name, dataset=dataset, selector=selector
        )

    async def run_adaptive_policy(
        self,
        *,
        dataset: BenchmarkDataset,
        router: AdaptiveRouter,
        cost_budget_usd: Decimal = Decimal("0.01"),
        latency_target_ms: float = 2000.0,
        constraints: RoutingConstraints | None = None,
    ) -> PolicyBenchmarkSummary:
        """Run contextual UCB1 and feed each observed outcome back into its policy."""
        if cost_budget_usd <= 0:
            raise ValueError("cost_budget_usd must be greater than zero")
        if latency_target_ms <= 0:
            raise ValueError("latency_target_ms must be greater than zero")

        total_quality = 0.0
        total_latency = 0.0
        total_cost = Decimal(0)
        passed_count = 0
        successful_requests = 0
        failures = 0
        priced_requests = 0

        for item in dataset.items:
            decision = router.route(item.prompt, constraints=constraints)
            provider, model_id = decision.selected_provider, decision.selected_model
            request = ProviderRequest(
                model=model_id,
                messages=[ChatMessage(role="user", content=item.prompt)],
            )
            try:
                response = await self._adapter_factory(provider).complete(request)
            except ProviderError:
                failures += 1
                router.record_outcome(
                    task_category=decision.task_category,
                    complexity_score=decision.complexity_score,
                    provider=provider,
                    model_id=model_id,
                    reward=0.0,
                )
                continue

            successful_requests += 1
            evaluation = evaluate_response(item, response.content)
            total_quality += evaluation.quality_score
            total_latency += response.latency_ms
            passed_count += int(evaluation.passed)

            snapshot = self._pricing_snapshots.get((provider, model_id))
            if snapshot is None:
                cost_efficiency = 0.0
            else:
                cost_record = calculate_cost(
                    request_id=item.item_id,
                    user_id="benchmark",
                    usage=response.usage,
                    snapshot=snapshot,
                )
                total_cost += cost_record.total_cost_usd
                priced_requests += 1
                cost_efficiency = max(
                    0.0,
                    min(1.0, 1.0 - float(cost_record.total_cost_usd / cost_budget_usd)),
                )

            latency_score = max(
                0.0, min(1.0, 1.0 - response.latency_ms / latency_target_ms)
            )
            reward = compute_reward(
                quality_score=evaluation.quality_score,
                cost_efficiency=cost_efficiency,
                latency_score=latency_score,
                min_quality_threshold=router.min_quality_threshold,
            )
            router.record_outcome(
                task_category=decision.task_category,
                complexity_score=decision.complexity_score,
                provider=provider,
                model_id=model_id,
                reward=reward,
            )

        return self._build_summary(
            policy_name=f"adaptive-ucb1:{router.policy_version}",
            dataset=dataset,
            total_quality=total_quality,
            total_latency=total_latency,
            total_cost=total_cost,
            passed_count=passed_count,
            successful_requests=successful_requests,
            failures=failures,
            priced_requests=priced_requests,
        )

    async def _execute_run(
        self,
        *,
        policy_name: str,
        dataset: BenchmarkDataset,
        selector: Callable[[str], tuple[str, str]],
    ) -> PolicyBenchmarkSummary:
        total_quality = 0.0
        total_latency = 0.0
        total_cost = Decimal(0)
        passed_count = 0
        successful_requests = 0
        failures = 0
        priced_requests = 0

        for item in dataset.items:
            provider, model_id = selector(item.prompt)
            request = ProviderRequest(
                model=model_id,
                messages=[ChatMessage(role="user", content=item.prompt)],
            )
            try:
                response = await self._adapter_factory(provider).complete(request)
            except ProviderError:
                failures += 1
                continue

            successful_requests += 1
            evaluation = evaluate_response(item, response.content)
            total_quality += evaluation.quality_score
            total_latency += response.latency_ms
            passed_count += int(evaluation.passed)

            snapshot = self._pricing_snapshots.get((provider, model_id))
            if snapshot is not None:
                cost_record = calculate_cost(
                    request_id=item.item_id,
                    user_id="benchmark",
                    usage=response.usage,
                    snapshot=snapshot,
                )
                total_cost += cost_record.total_cost_usd
                priced_requests += 1

        return self._build_summary(
            policy_name=policy_name,
            dataset=dataset,
            total_quality=total_quality,
            total_latency=total_latency,
            total_cost=total_cost,
            passed_count=passed_count,
            successful_requests=successful_requests,
            failures=failures,
            priced_requests=priced_requests,
        )

    @staticmethod
    def _build_summary(
        *,
        policy_name: str,
        dataset: BenchmarkDataset,
        total_quality: float,
        total_latency: float,
        total_cost: Decimal,
        passed_count: int,
        successful_requests: int,
        failures: int,
        priced_requests: int,
    ) -> PolicyBenchmarkSummary:
        sample_size = len(dataset.items)
        return PolicyBenchmarkSummary(
            run_id=str(uuid.uuid4()),
            policy_name=policy_name,
            dataset_name=dataset.name,
            dataset_version=dataset.version,
            sample_size=sample_size,
            failures=failures,
            pass_rate=round(passed_count / sample_size, 4) if sample_size else 0.0,
            avg_quality_score=(
                round(total_quality / successful_requests, 4)
                if successful_requests else 0.0
            ),
            avg_latency_ms=(
                round(total_latency / successful_requests, 2)
                if successful_requests else 0.0
            ),
            total_cost_usd=total_cost,
            successful_requests=successful_requests,
            priced_requests=priced_requests,
            pricing_coverage=(
                round(priced_requests / successful_requests, 4)
                if successful_requests else 0.0
            ),
        )
