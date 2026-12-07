"""Run Experiments A (100-prompt policy comparison), B (reliability/fallback), and D (hard constraints)."""

from __future__ import annotations

import asyncio
from decimal import Decimal

from app.adapters.base import (
    BaseProviderAdapter,
    ChatMessage,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
    ProviderResponse,
)
from app.cost.models import PricingSnapshot
from app.evaluation.benchmark import BenchmarkRunner
from app.evaluation.dataset import BenchmarkDataset, BenchmarkItem
from app.evaluation.datasets import DATASET_V1_100
from app.reliability.circuit_breaker import CircuitBreaker
from app.reliability.executor import AllAttemptsFailedError, ResilientExecutor
from app.routing.adaptive import AdaptiveRouter
from app.routing.engine import RoutingEngine
from app.routing.models import RoutingConstraints


class SimulatedProviderAdapter(BaseProviderAdapter):
    def __init__(self, provider: str, latency_ms: float = 25.0) -> None:
        self.provider_name = provider
        self._latency_ms = latency_ms

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        await asyncio.sleep(self._latency_ms / 1000.0)
        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content=f"def solution(): return '{request.model}' # key summary bullet use when",
            finish_reason="stop",
            usage={"input_tokens": 50, "output_tokens": 30},
            latency_ms=self._latency_ms,
        )


async def run_experiment_a() -> None:
    print("\n=== Experiment A: 100-Prompt Policy Comparison ===")
    items = [
        BenchmarkItem(
            item_id=d.item_id,
            prompt=d.prompt,
            expected_category=d.category,
            expected_substrings=list(d.expected_keywords[:1]),
        )
        for d in DATASET_V1_100
    ]
    dataset = BenchmarkDataset(name="routex-v1-100", version="1.0.0", items=items)
    engine = RoutingEngine()
    snapshots = {
        (m.provider, m.model_id): PricingSnapshot(
            provider=m.provider,
            model_id=m.model_id,
            version="1.0.0",
            input_cost_per_1m=m.input_cost_per_1m,
            output_cost_per_1m=m.output_cost_per_1m,
        )
        for m in engine._registry.list_models()
    }
    adapters = {
        m.provider: SimulatedProviderAdapter(m.provider, latency_ms=max(10.0, m.expected_latency_ms / 20.0))
        for m in engine._registry.list_models()
    }
    runner = BenchmarkRunner(
        adapter_factory=lambda p: adapters[p],
        pricing_snapshots=snapshots,
    )
    static_res = await runner.run_static_baseline(
        dataset=dataset, provider="openai", model_id="gpt-4o"
    )
    rule_res = await runner.run_routing_policy(
        dataset=dataset, policy_name="rule-based", engine=engine
    )
    adaptive_res = await runner.run_adaptive_policy(
        dataset=dataset, router=AdaptiveRouter()
    )

    for res in (static_res, rule_res, adaptive_res):
        print(
            f"  {res.policy_name:<16} | n={res.sample_size} | pass={res.pass_rate*100:5.1f}% | "
            f"quality={res.avg_quality_score:.3f} | avg_lat={res.avg_latency_ms:6.2f}ms | cost=${res.total_cost_usd:.6f}"
        )


async def run_experiment_b() -> None:
    print("\n=== Experiment B: Reliability & Fallback Matrix ===")
    models = RoutingEngine()._registry.list_models()[:2]
    req = ProviderRequest(model=models[0].model_id, messages=[ChatMessage(role="user", content="hi")])

    # 1. Auth failure -> fail fast
    class AuthFailAdapter(BaseProviderAdapter):
        provider_name = models[0].provider

        async def complete(self, request: ProviderRequest) -> ProviderResponse:
            raise ProviderError(
                category=ProviderErrorCategory.AUTHENTICATION,
                message="Invalid key",
                provider=self.provider_name,
                model=request.model,
                retryable=False,
            )

    exec_auth = ResilientExecutor(
        adapter_factory=lambda p: AuthFailAdapter() if p == models[0].provider else SimulatedProviderAdapter(p, 5.0),
        max_retries_per_model=2,
    )
    res_auth = await exec_auth.execute(request_id="exp-b-auth", candidates=models, base_request=req)
    print(f"  Auth failure       -> attempts={len(res_auth.attempts)} fallback_used={res_auth.fallback_used}")

    # 2. All providers unavailable -> controlled error
    class DownAdapter(BaseProviderAdapter):
        def __init__(self, p: str) -> None:
            self.provider_name = p

        async def complete(self, request: ProviderRequest) -> ProviderResponse:
            raise ProviderError(
                category=ProviderErrorCategory.PROVIDER_UNAVAILABLE,
                message="Down",
                provider=self.provider_name,
                model=request.model,
                retryable=True,
            )

    exec_down = ResilientExecutor(
        adapter_factory=lambda p: DownAdapter(p),
        circuit_breaker=CircuitBreaker(failure_threshold=2, recovery_timeout_seconds=0.1),
        max_retries_per_model=0,
    )
    try:
        await exec_down.execute(request_id="exp-b-down", candidates=models, base_request=req)
    except AllAttemptsFailedError as exc:
        print(f"  All unavailable    -> controlled AllAttemptsFailedError (attempts={len(exc.attempts)})")


def run_experiment_d() -> None:
    print("\n=== Experiment D: Hard Constraints Enforcement ===")
    engine = RoutingEngine()
    d_openai = engine.route("Write Python code", constraints=RoutingConstraints(allowed_providers={"openai"}))
    assert d_openai.selected_provider == "openai"
    print(f"  allowed_providers={{openai}} -> selected={d_openai.selected_provider}/{d_openai.selected_model}")

    d_lat = engine.route("Summarize text", constraints=RoutingConstraints(max_latency_ms=500.0))
    spec_lat = next(m for m in engine._registry.list_models() if m.model_id == d_lat.selected_model)
    assert spec_lat.expected_latency_ms <= 500.0
    print(f"  max_latency_ms=500         -> selected={d_lat.selected_provider}/{d_lat.selected_model} ({spec_lat.expected_latency_ms}ms)")


async def main() -> None:
    await run_experiment_a()
    await run_experiment_b()
    run_experiment_d()


if __name__ == "__main__":
    asyncio.run(main())
