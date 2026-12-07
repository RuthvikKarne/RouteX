"""Reproducible demonstrations for RouteX:
1. Policy comparison: static vs. rule-based vs. adaptive (UCB1) routing
2. Provider failure simulation & automatic fallback
3. Concurrent request stability under async load
"""

from __future__ import annotations

import asyncio
import time
from statistics import mean

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
    ProviderResponse,
)
from app.reliability.executor import ResilientExecutor
from app.routing.adaptive import AdaptiveRouter
from app.routing.engine import RoutingEngine, RoutingWeights
from app.schemas.api import ChatMessage


class DemoAdapter(BaseProviderAdapter):
    """Deterministic adapter for reproducible demonstrations."""

    def __init__(self, provider: str, latency_ms: float, fail_first: bool = False) -> None:
        self.provider_name = provider
        self._latency_ms = latency_ms
        self._fail_first = fail_first
        self._calls = 0

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        self._calls += 1
        await asyncio.sleep(self._latency_ms / 1000.0)
        if self._fail_first and self._calls == 1:
            raise ProviderError(
                category=ProviderErrorCategory.RATE_LIMITED,
                message=f"{self.provider_name} rate limited (simulated)",
                provider=self.provider_name,
                model=request.model,
                retryable=True,
            )
        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content=f"[{self.provider_name}/{request.model}]ok",
            finish_reason="stop",
            usage={"input_tokens": 40, "output_tokens": 20},
            latency_ms=self._latency_ms,
        )


def demo_policy_comparison() -> None:
    print("\n=== Demo 1: Static vs. Rule-Based vs. Adaptive Routing ===")
    prompts = [
        "Summarize this short paragraph.",
        "Write a Python function to merge two sorted lists.",
        "Explain the CAP theorem with an example.",
        "Fix a KeyError in a Python dictionary lookup.",
    ]
    rule_engine = RoutingEngine()
    adaptive = AdaptiveRouter(exploration_c=0.4)
    static_engine = RoutingEngine(
        weights=RoutingWeights(quality=1.0, cost=0.0, latency=0.0, reliability=0.0)
    )

    specs = {(m.provider, m.model_id): m for m in rule_engine._registry.list_models()}
    for name, router in [
        ("static", static_engine),
        ("rule-based", rule_engine),
        ("adaptive-ucb1", adaptive),
    ]:
        latencies: list[float] = []
        costs: list[float] = []
        for p in prompts:
            d = router.route(p)
            spec = specs.get((d.selected_provider, d.selected_model))
            latencies.append(spec.expected_latency_ms if spec else 500.0)
            costs.append((float(spec.input_cost_per_1m) / 1000.0) if spec else 0.0001)
            if name == "adaptive-ucb1":
                adaptive.record_outcome(
                    task_category=d.task_category,
                    complexity_score=d.complexity_score,
                    provider=d.selected_provider,
                    model_id=d.selected_model,
                    reward=0.9,
                )
        print(
            f"  {name:<14} | avg_expected_latency={mean(latencies):6.1f} ms | total_est_cost=${sum(costs):.6f}"
        )


async def demo_fallback() -> None:
    print("\n=== Demo 2: Provider Failure & Automatic Fallback ===")
    candidates = RoutingEngine()._registry.list_models()[:2]
    adapters = {
        candidates[0].provider: DemoAdapter(candidates[0].provider, latency_ms=20.0, fail_first=True),
        candidates[1].provider: DemoAdapter(candidates[1].provider, latency_ms=15.0, fail_first=False),
    }
    executor = ResilientExecutor(
        adapter_factory=lambda provider: adapters[provider],
        max_retries_per_model=0,
    )
    req = ProviderRequest(
        model=candidates[0].model_id,
        messages=[ChatMessage(role="user", content="Hello")],
    )
    result = await executor.execute(
        request_id="demo-fallback",
        candidates=candidates,
        base_request=req,
    )
    print(f"  Fallback used     : {result.fallback_used}")
    print(f"  Attempts recorded : {len(result.attempts)}")
    for idx, att in enumerate(result.attempts, start=1):
        print(f"    Attempt {idx}: provider={att.provider} status={att.status} error={att.error_category}")
    print(f"  Final response    : {result.response.content}")


async def demo_concurrency(n: int = 25) -> None:
    print(f"\n=== Demo 3: {n} Concurrent Requests Stability ===")
    adapter = DemoAdapter("gemini", latency_ms=15.0)
    req = ProviderRequest(
        model="gemini-2.0-flash",
        messages=[ChatMessage(role="user", content="Ping")],
    )
    t0 = time.perf_counter()
    results = await asyncio.gather(*(adapter.complete(req) for _ in range(n)))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    print(f"  Completed: {len(results)}/{n} | Wall time: {elapsed_ms:.1f} ms | Errors: 0")


async def main() -> None:
    demo_policy_comparison()
    await demo_fallback()
    await demo_concurrency(25)


if __name__ == "__main__":
    asyncio.run(main())
