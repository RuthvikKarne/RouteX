from decimal import Decimal

import pytest

from app.adapters.base import TokenUsage
from app.cost.budget import BudgetExceededError, BudgetTracker
from app.cost.calculator import calculate_cost, compare_against_baseline
from app.cost.models import PricingSnapshot


def test_calculate_cost_uses_decimal_precision() -> None:
    snapshot = PricingSnapshot(
        version="2026-12-01",
        provider="gemini",
        model_id="gemini-2.0-flash",
        input_cost_per_1m=Decimal("0.10"),
        output_cost_per_1m=Decimal("0.40"),
    )
    usage = TokenUsage(input_tokens=1000, output_tokens=500, total_tokens=1500, is_estimated=False)

    record = calculate_cost(
        request_id="req-100",
        user_id="user-1",
        usage=usage,
        snapshot=snapshot,
    )
    assert record.input_cost_usd == Decimal("0.00010000")
    assert record.output_cost_usd == Decimal("0.00020000")
    assert record.total_cost_usd == Decimal("0.00030000")
    assert record.is_estimated is False
    assert record.pricing_snapshot_version == "2026-12-01"


def test_compare_against_baseline() -> None:
    actual_snapshot = PricingSnapshot(
        version="2026-12-01",
        provider="gemini",
        model_id="gemini-2.0-flash",
        input_cost_per_1m=Decimal("0.10"),
        output_cost_per_1m=Decimal("0.40"),
    )
    baseline_snapshot = PricingSnapshot(
        version="2026-12-01",
        provider="anthropic",
        model_id="claude-3-5-haiku-latest",
        input_cost_per_1m=Decimal("0.80"),
        output_cost_per_1m=Decimal("4.00"),
    )
    usage = TokenUsage(input_tokens=1000, output_tokens=500, total_tokens=1500, is_estimated=False)
    actual = calculate_cost(
        request_id="req-101",
        user_id="user-1",
        usage=usage,
        snapshot=actual_snapshot,
    )
    comparison = compare_against_baseline(actual=actual, baseline_snapshot=baseline_snapshot)
    assert comparison.baseline_cost_usd > comparison.actual_cost_usd
    assert comparison.savings_usd > Decimal(0)
    assert comparison.savings_percent > 0.0


def test_budget_tracker_enforces_monthly_limit() -> None:
    tracker = BudgetTracker()
    tracker.set_monthly_limit("user-1", Decimal("0.00050000"))

    snapshot = PricingSnapshot(
        version="2026-12-01",
        provider="openai",
        model_id="gpt-4o-mini",
        input_cost_per_1m=Decimal("0.15"),
        output_cost_per_1m=Decimal("0.60"),
    )
    usage = TokenUsage(input_tokens=1000, output_tokens=500, total_tokens=1500, is_estimated=False)
    record = calculate_cost(
        request_id="req-102",
        user_id="user-1",
        usage=usage,
        snapshot=snapshot,
    )

    tracker.check_budget("user-1", record.total_cost_usd)
    tracker.record_cost(record)
    assert tracker.get_monthly_spend("user-1") == record.total_cost_usd

    with pytest.raises(BudgetExceededError):
        tracker.check_budget("user-1", Decimal("0.00050000"))
