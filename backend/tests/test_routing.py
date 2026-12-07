from decimal import Decimal

import pytest

from app.routing.classifier import classify_task, estimate_complexity
from app.routing.engine import NoEligibleModelError, RoutingEngine
from app.routing.models import RoutingConstraints, RoutingWeights, TaskCategory


@pytest.mark.parametrize(
    ("prompt", "expected"),
    [
        ("Write a Python function to parse JSON", TaskCategory.CODING),
        ("Solve for x in this differential equation", TaskCategory.MATH),
        ("Compare the architecture tradeoffs of monolith vs microservices", TaskCategory.REASONING),
        ("Summarize this article in 3 bullet points", TaskCategory.SUMMARIZATION),
        ("Extract all entities into a structured table", TaskCategory.EXTRACTION),
        ("Write a short poem about servers", TaskCategory.CREATIVE),
        ("Hello there!", TaskCategory.GENERAL),
    ],
)
def test_classify_task(prompt: str, expected: TaskCategory) -> None:
    assert classify_task(prompt) == expected


def test_estimate_complexity_increases_with_constraints_and_tokens() -> None:
    simple = estimate_complexity("Hi", estimated_input_tokens=10, task_category=TaskCategory.GENERAL)
    complex_p = estimate_complexity(
        "You must analyze this step by step and output only valid JSON.",
        estimated_input_tokens=12000,
        task_category=TaskCategory.REASONING,
    )
    assert 0.0 <= simple < complex_p <= 1.0


def test_routing_weights_must_sum_to_one() -> None:
    with pytest.raises(ValueError, match="sum to 1.0"):
        RoutingWeights(quality=0.5, cost=0.5, latency=0.5, reliability=0.0)


def test_routing_engine_enforces_hard_constraints_before_scoring() -> None:
    engine = RoutingEngine()
    decision = engine.route(
        "Summarize this document.",
        constraints=RoutingConstraints(
            allowed_providers={"openai"},
            max_latency_ms=700.0,
        ),
    )
    assert decision.selected_provider == "openai"
    assert decision.selected_model == "gpt-4o-mini"
    rejected = [e for e in decision.eligibility_results if not e.eligible]
    assert len(rejected) == len(engine._registry.list_models()) - 1
    assert all("allowed_providers" in " ".join(r.reasons) for r in rejected)


def test_routing_engine_raises_when_no_model_is_eligible() -> None:
    engine = RoutingEngine()
    with pytest.raises(NoEligibleModelError):
        engine.route(
            "Hello",
            constraints=RoutingConstraints(
                max_cost_usd=Decimal("0.0000001"),
                estimated_input_tokens=10000,
                estimated_output_tokens=1000,
            ),
        )


def test_routing_engine_prefers_cheaper_faster_model_when_cost_weighted() -> None:
    engine = RoutingEngine(
        weights=RoutingWeights(quality=0.1, cost=0.6, latency=0.2, reliability=0.1)
    )
    decision = engine.route("Write a Python script to sort a list.")
    assert decision.selected_provider in {"gemini", "groq", "nvidia"}
    assert decision.task_category == TaskCategory.CODING
    assert decision.policy_id == "deterministic-default"
