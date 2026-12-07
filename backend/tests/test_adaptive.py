import pytest

from app.routing.adaptive import AdaptiveRouter, compute_reward
from app.routing.models import RoutingConstraints, TaskCategory


def test_compute_reward_enforces_quality_threshold() -> None:
    assert (
        compute_reward(
            quality_score=0.4,
            cost_efficiency=1.0,
            latency_score=1.0,
            min_quality_threshold=0.6,
        )
        == 0.0
    )
    good = compute_reward(
        quality_score=0.9,
        cost_efficiency=0.8,
        latency_score=0.7,
        min_quality_threshold=0.6,
    )
    assert 0.0 < good <= 1.0


def test_adaptive_router_explores_then_exploits_eligible_models() -> None:
    router = AdaptiveRouter(exploration_c=0.5)
    prompt = "Write a Python function to reverse a string."

    # First decision explores highest-quality unexplored arm
    d1 = router.route(prompt)
    assert d1.policy_id == "adaptive-ucb1"

    # Record strong reward for gemini-2.0-flash and poor reward for others
    router.record_outcome(
        task_category=TaskCategory.CODING,
        complexity_score=d1.complexity_score,
        provider="gemini",
        model_id="gemini-2.0-flash",
        reward=0.95,
    )
    router.record_outcome(
        task_category=TaskCategory.CODING,
        complexity_score=d1.complexity_score,
        provider="openai",
        model_id="gpt-4o-mini",
        reward=0.20,
    )
    router.record_outcome(
        task_category=TaskCategory.CODING,
        complexity_score=d1.complexity_score,
        provider="anthropic",
        model_id="claude-3-5-haiku-latest",
        reward=0.20,
    )
    router.record_outcome(
        task_category=TaskCategory.CODING,
        complexity_score=d1.complexity_score,
        provider="groq",
        model_id="llama-3.3-70b-versatile",
        reward=0.20,
    )
    router.record_outcome(
        task_category=TaskCategory.CODING,
        complexity_score=d1.complexity_score,
        provider="nvidia",
        model_id="meta/llama-3.1-70b-instruct",
        reward=0.20,
    )

    d2 = router.route(prompt)
    assert d2.selected_provider == "gemini"
    assert d2.selected_model == "gemini-2.0-flash"


def test_adaptive_router_never_violates_hard_constraints() -> None:
    router = AdaptiveRouter()
    d = router.route(
        "Summarize this.",
        constraints=RoutingConstraints(allowed_providers={"openai"}),
    )
    assert d.selected_provider == "openai"


def test_adaptive_router_versioning_and_rollback() -> None:
    router = AdaptiveRouter(policy_version="adaptive-v1")
    router.snapshot_and_bump("adaptive-v2")
    assert router.policy_version == "adaptive-v2"
    restored = router.rollback()
    assert restored == "adaptive-v1"
    with pytest.raises(ValueError, match="No previous policy version"):
        router.rollback()
