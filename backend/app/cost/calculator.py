from decimal import ROUND_HALF_UP, Decimal

from app.adapters.base import TokenUsage
from app.cost.models import CostRecord, PricingSnapshot, SavingsComparison

_MILLION = Decimal(1000000)
_QUANT = Decimal("0.00000001")


def calculate_cost(
    *,
    request_id: str,
    user_id: str,
    usage: TokenUsage,
    snapshot: PricingSnapshot,
) -> CostRecord:
    """Calculate exact Decimal cost from token usage and a versioned pricing snapshot."""
    input_cost = ((Decimal(usage.input_tokens) / _MILLION) * snapshot.input_cost_per_1m).quantize(
        _QUANT, rounding=ROUND_HALF_UP
    )
    output_cost = ((Decimal(usage.output_tokens) / _MILLION) * snapshot.output_cost_per_1m).quantize(
        _QUANT, rounding=ROUND_HALF_UP
    )
    total_cost = (input_cost + output_cost).quantize(_QUANT, rounding=ROUND_HALF_UP)

    return CostRecord(
        request_id=request_id,
        user_id=user_id,
        provider=snapshot.provider,
        model_id=snapshot.model_id,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        input_cost_usd=input_cost,
        output_cost_usd=output_cost,
        total_cost_usd=total_cost,
        is_estimated=usage.is_estimated,
        pricing_snapshot_version=snapshot.version,
    )


def compare_against_baseline(
    *,
    actual: CostRecord,
    baseline_snapshot: PricingSnapshot,
) -> SavingsComparison:
    """Compare actual request cost against what a static baseline model would have cost."""
    baseline_input = (
        (Decimal(actual.input_tokens) / _MILLION) * baseline_snapshot.input_cost_per_1m
    ).quantize(_QUANT, rounding=ROUND_HALF_UP)
    baseline_output = (
        (Decimal(actual.output_tokens) / _MILLION) * baseline_snapshot.output_cost_per_1m
    ).quantize(_QUANT, rounding=ROUND_HALF_UP)
    baseline_total = (baseline_input + baseline_output).quantize(_QUANT, rounding=ROUND_HALF_UP)

    savings = baseline_total - actual.total_cost_usd
    if baseline_total > Decimal(0):
        savings_pct = float((savings / baseline_total) * Decimal(100))
    else:
        savings_pct = 0.0

    return SavingsComparison(
        actual_cost_usd=actual.total_cost_usd,
        baseline_model=f"{baseline_snapshot.provider}/{baseline_snapshot.model_id}",
        baseline_cost_usd=baseline_total,
        savings_usd=savings,
        savings_percent=round(savings_pct, 2),
    )
