from decimal import Decimal

import pytest

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.cost.models import PricingSnapshot
from app.evaluation.benchmark import BenchmarkRunner
from app.evaluation.dataset import default_benchmark_dataset
from app.evaluation.evaluators import evaluate_response
from app.routing.adaptive import AdaptiveRouter
from app.routing.engine import RoutingEngine
from app.routing.models import RoutingConstraints


class _MockEvalAdapter(BaseProviderAdapter):
    def __init__(self, provider_name: str, latency_ms: float) -> None:
        self.provider_name = provider_name
        self._latency_ms = latency_ms

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        prompt = request.messages[-1].content.lower()
        if "python" in prompt:
            content = "def add(a, b): return a + b"
        elif "12 * 12" in prompt:
            content = "144"
        elif "json" in prompt:
            content = '{"name": "Alice", "role": "Engineer"}'
        else:
            content = "RouteX routes LLM requests efficiently."

        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content=content,
            finish_reason="stop",
            usage=TokenUsage(input_tokens=20, output_tokens=10, total_tokens=30),
            latency_ms=self._latency_ms,
        )


def test_evaluate_response_checks_json_and_substrings() -> None:
    dataset = default_benchmark_dataset()
    extract_item = next(i for i in dataset.items if i.item_id == "extract-1")

    ok = evaluate_response(extract_item, '{"name": "Alice"}')
    assert ok.passed is True
    assert ok.quality_score == 1.0

    bad = evaluate_response(extract_item, "not json")
    assert bad.passed is False
    assert bad.checks["valid_json"] is False


@pytest.mark.asyncio
async def test_benchmark_runner_compares_static_vs_rule_based() -> None:
    dataset = default_benchmark_dataset()
    adapters = {
        "openai": _MockEvalAdapter("openai", latency_ms=100.0),
        "gemini": _MockEvalAdapter("gemini", latency_ms=50.0),
        "anthropic": _MockEvalAdapter("anthropic", latency_ms=120.0),
        "groq": _MockEvalAdapter("groq", latency_ms=40.0),
        "nvidia": _MockEvalAdapter("nvidia", latency_ms=90.0),
    }
    snapshots = {
        ("openai", "gpt-4o-mini"): PricingSnapshot(
            version="2026-12-01",
            provider="openai",
            model_id="gpt-4o-mini",
            input_cost_per_1m=Decimal("0.15"),
            output_cost_per_1m=Decimal("0.60"),
        ),
        ("gemini", "gemini-2.0-flash"): PricingSnapshot(
            version="2026-12-01",
            provider="gemini",
            model_id="gemini-2.0-flash",
            input_cost_per_1m=Decimal("0.10"),
            output_cost_per_1m=Decimal("0.40"),
        ),
        ("anthropic", "claude-3-5-haiku-latest"): PricingSnapshot(
            version="2026-12-01",
            provider="anthropic",
            model_id="claude-3-5-haiku-latest",
            input_cost_per_1m=Decimal("0.80"),
            output_cost_per_1m=Decimal("4.00"),
        ),
    }

    runner = BenchmarkRunner(
        adapter_factory=lambda p: adapters[p],
        pricing_snapshots=snapshots,
    )

    static_summary = await runner.run_static_baseline(
        dataset=dataset,
        provider="anthropic",
        model_id="claude-3-5-haiku-latest",
    )
    routed_summary = await runner.run_routing_policy(
        dataset=dataset,
        engine=RoutingEngine(),
    )

    assert static_summary.sample_size == 4
    assert routed_summary.sample_size == 4
    assert static_summary.pass_rate == 1.0
    assert routed_summary.pass_rate == 1.0
    assert routed_summary.total_cost_usd <= static_summary.total_cost_usd



class _FailFirstAdapter(_MockEvalAdapter):
    def __init__(self, provider_name: str, latency_ms: float) -> None:
        super().__init__(provider_name, latency_ms)
        self.calls = 0

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        self.calls += 1
        if self.calls == 1:
            raise ProviderError(
                message="simulated timeout",
                category=ProviderErrorCategory.TIMEOUT,
                provider=self.provider_name,
                model=request.model,
                retryable=True,
            )
        return await super().complete(request)


@pytest.mark.asyncio
async def test_benchmark_averages_latency_over_successful_requests() -> None:
    dataset = default_benchmark_dataset()
    adapter = _FailFirstAdapter("openai", latency_ms=100.0)
    runner = BenchmarkRunner(
        adapter_factory=lambda _: adapter,
        pricing_snapshots={},
    )

    summary = await runner.run_static_baseline(
        dataset=dataset,
        provider="openai",
        model_id="gpt-4o-mini",
    )

    assert summary.sample_size == 4
    assert summary.successful_requests == 3
    assert summary.failures == 1
    assert summary.avg_latency_ms == 100.0
    assert summary.priced_requests == 0
    assert summary.pricing_coverage == 0.0
    assert summary.pass_rate == 0.75


@pytest.mark.asyncio
async def test_adaptive_benchmark_records_outcomes_and_reports_pricing_coverage() -> None:
    dataset = default_benchmark_dataset()
    adapters = {
        "openai": _MockEvalAdapter("openai", latency_ms=80.0),
        "gemini": _MockEvalAdapter("gemini", latency_ms=80.0),
        "anthropic": _MockEvalAdapter("anthropic", latency_ms=80.0),
        "groq": _MockEvalAdapter("groq", latency_ms=80.0),
        "nvidia": _MockEvalAdapter("nvidia", latency_ms=80.0),
    }
    snapshot = PricingSnapshot(
        version="2026-12-01",
        provider="openai",
        model_id="gpt-4o-mini",
        input_cost_per_1m=Decimal("0.15"),
        output_cost_per_1m=Decimal("0.60"),
    )
    runner = BenchmarkRunner(
        adapter_factory=lambda provider: adapters[provider],
        pricing_snapshots={("openai", "gpt-4o-mini"): snapshot},
    )

    summary = await runner.run_adaptive_policy(
        dataset=dataset,
        router=AdaptiveRouter(),
        constraints=RoutingConstraints(allowed_providers={"openai"}),
    )

    assert summary.policy_name.startswith("adaptive-ucb1:")
    assert summary.sample_size == 4
    assert summary.successful_requests == 4
    assert summary.failures == 0
    assert summary.avg_latency_ms == 80.0
    assert summary.priced_requests == 4
    assert summary.pricing_coverage == 1.0
