from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class PricingSnapshot(BaseModel):
    """Versioned pricing snapshot for a provider/model."""

    version: str
    provider: str
    model_id: str
    input_cost_per_1m: Decimal = Field(ge=Decimal(0))
    output_cost_per_1m: Decimal = Field(ge=Decimal(0))
    captured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class CostRecord(BaseModel):
    """Calculated cost record for a single request/attempt."""

    request_id: str
    user_id: str
    provider: str
    model_id: str
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    input_cost_usd: Decimal = Field(ge=Decimal(0))
    output_cost_usd: Decimal = Field(ge=Decimal(0))
    total_cost_usd: Decimal = Field(ge=Decimal(0))
    is_estimated: bool
    pricing_snapshot_version: str


class SavingsComparison(BaseModel):
    """Comparison of actual cost against a static baseline model."""

    actual_cost_usd: Decimal
    baseline_model: str
    baseline_cost_usd: Decimal
    savings_usd: Decimal
    savings_percent: float
