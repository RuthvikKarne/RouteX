import pytest

from app.adapters.base import ChatMessage, ProviderError, ProviderRequest
from app.evaluation.simulation import (
    SimulatedProviderAdapter,
    build_performance_dataset,
)
from app.routing.registry import ModelRegistry
from scripts.run_performance_benchmark import run


@pytest.mark.parametrize("sample_size", [0, 1, 3])
def test_performance_dataset_rejects_too_few_samples(sample_size: int) -> None:
    with pytest.raises(ValueError, match="at least 4"):
        build_performance_dataset(sample_size)


def test_performance_dataset_is_balanced_and_reproducible() -> None:
    first = build_performance_dataset(100)
    second = build_performance_dataset(100)

    assert first.model_dump() == second.model_dump()
    assert len(first.items) == 100
    counts = {}
    for item in first.items:
        counts[item.expected_category] = counts.get(item.expected_category, 0) + 1
    assert set(counts.values()) == {25}


@pytest.mark.asyncio
async def test_simulated_provider_is_repeatable_and_returns_valid_response() -> None:
    model = ModelRegistry().get_model("groq", "llama-3.1-8b-instant")
    assert model is not None
    adapter = SimulatedProviderAdapter("groq", failure_rate=0.0)

    response = await adapter.complete(
        ProviderRequest(
            model=model.model_id,
            messages=[
                ChatMessage(
                    role="user",
                    content="Calculate 12 * 12. Benchmark case 0001.",
                )
            ],
        )
    )
    assert response.content == "144"
    assert response.latency_ms == model.expected_latency_ms


@pytest.mark.asyncio
async def test_simulated_provider_failure_rate_one_always_fails() -> None:
    adapter = SimulatedProviderAdapter("groq", failure_rate=1.0)
    with pytest.raises(ProviderError, match="simulated provider outage"):
        await adapter.complete(
            ProviderRequest(
                model="llama-3.1-8b-instant",
                messages=[
                    ChatMessage(
                        role="user",
                        content="Calculate 12 * 12. Benchmark case 0001.",
                    )
                ],
            )
        )


@pytest.mark.asyncio
async def test_three_policy_benchmark_smoke_run() -> None:
    report = await run(samples=8, failure_rate=0.0)

    assert report["configuration"]["samples"] == 8
    assert set(report["results"]) == {
        "static_baseline",
        "deterministic",
        "adaptive_ucb1",
    }
    for summary in report["results"].values():
        assert summary["sample_size"] == 8
        assert summary["successful_requests"] == 8
        assert summary["failures"] == 0
