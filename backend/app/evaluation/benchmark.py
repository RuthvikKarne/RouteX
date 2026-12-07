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
from app.routing.adaptive import AdaptiveRouter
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
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BenchmarkRunner:
    """Runs reproducible comparisons between static baselines and routing policies."""

    def __init__(
        self,
        *,
        adapter_factory: Callable[[str], BaseProviderAdapter],
        pricing_snapshots: dict[tuple[str, str], PricingSnapshot],
    ) -> None:
        self._adapter_factory = adapter_factory
        self._pricing_snapshots = pricing_snapshots

    async def run_static_baseline(
        self,
        *,
        dataset: BenchmarkDataset,
        provider: str,
        model_id: str,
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
            policy_name=policy_name,
            dataset=dataset,
            selector=selector,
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
        failures = 0

        for item in dataset.items:
            provider, model_id = selector(item.prompt)
            adapter = self._adapter_factory(provider)
            req = ProviderRequest(
                model=model_id,
                messages=[ChatMessage(role="user", content=item.prompt)],
            )
            try:
                res = await adapter.complete(req)
                eval_res = evaluate_response(item, res.content)
                total_quality += eval_res.quality_score
                total_latency += res.latency_ms
                if eval_res.passed:
                    passed_count += 1
                snapshot = self._pricing_snapshots.get((provider, model_id))
                if snapshot is not None:
                    cost_rec = calculate_cost(
                        request_id=item.item_id,
                        user_id="benchmark",
                        usage=res.usage,
                        snapshot=snapshot,
                    )
                    total_cost += cost_rec.total_cost_usd
            except ProviderError:
                failures += 1

        n = len(dataset.items)
        successful = n - failures
        return PolicyBenchmarkSummary(
            run_id=str(uuid.uuid4()),
            policy_name=policy_name,
            dataset_name=dataset.name,
            dataset_version=dataset.version,
            sample_size=n,
            failures=failures,
            pass_rate=round(passed_count / n, 4) if n else 0.0,
            avg_quality_score=round(total_quality / n, 4) if n else 0.0,
            avg_latency_ms=round(total_latency / successful, 2) if successful else 0.0,
            total_cost_usd=total_cost,
        )

    async def run_adaptive_policy(
        self,
        *,
        dataset: BenchmarkDataset,
        router: AdaptiveRouter | None = None,
        constraints: RoutingConstraints | None = None,
    ) -> PolicyBenchmarkSummary:
        """Run an adaptive UCB1 routing policy and update rewards per item."""
        adaptive = router or AdaptiveRouter()
        passed_count = 0
        failures = 0
        total_quality = 0.0
        total_latency = 0.0
        total_cost = Decimal("0")

        for item in dataset.items:
            decision = adaptive.route(item.prompt, constraints=constraints)
            provider = decision.selected_provider
            model_id = decision.selected_model
            adapter = self._adapter_factory(provider)
            try:
                res = await adapter.complete(
                    ProviderRequest(
                        model=model_id,
                        messages=[ChatMessage(role="user", content=item.prompt)],
                    )
                )
                eval_res = evaluate_response(item, res.content)
                total_quality += eval_res.quality_score
                total_latency += res.latency_ms
                if eval_res.passed:
                    passed_count += 1
                snapshot = self._pricing_snapshots.get((provider, model_id))
                item_cost = Decimal("0")
                if snapshot is not None:
                    cost_rec = calculate_cost(
                        request_id=item.item_id,
                        user_id="benchmark",
                        usage=res.usage,
                        snapshot=snapshot,
                    )
                    item_cost = cost_rec.total_cost_usd
                    total_cost += item_cost

                latency_score = max(0.0, 1.0 - min(res.latency_ms, 5000.0) / 5000.0)
                cost_score = max(0.0, 1.0 - min(float(item_cost), 0.05) / 0.05)
                reward = 0.6 * eval_res.quality_score + 0.2 * latency_score + 0.2 * cost_score
                adaptive.record_outcome(
                    task_category=decision.task_category,
                    complexity_score=decision.complexity_score,
                    provider=provider,
                    model_id=model_id,
                    reward=reward,
                )
            except ProviderError:
                failures += 1

        n = len(dataset.items)
        successful = n - failures
        return PolicyBenchmarkSummary(
            run_id=str(uuid.uuid4()),
            policy_name="adaptive-ucb1",
            dataset_name=dataset.name,
            dataset_version=dataset.version,
            sample_size=n,
            failures=failures,
            pass_rate=round(passed_count / n, 4) if n else 0.0,
            avg_quality_score=round(total_quality / n, 4) if n else 0.0,
            avg_latency_ms=round(total_latency / successful, 2) if successful else 0.0,
            total_cost_usd=total_cost,
        )
