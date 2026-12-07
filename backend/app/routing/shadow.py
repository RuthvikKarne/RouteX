from decimal import Decimal
import random

from pydantic import BaseModel


class ShadowComparison(BaseModel):
    request_id: str
    primary_model: str
    shadow_model: str
    latency_delta_ms: float
    cost_delta_usd: Decimal


class ShadowRouter:
    """Selects a shadow/canary model for a configured fraction of traffic and records deltas."""

    def __init__(self, *, sample_rate: float = 0.05) -> None:
        self._sample_rate = sample_rate
        self.comparisons: list[ShadowComparison] = []

    def should_shadow(self, *, rng: random.Random | None = None) -> bool:
        r = rng.random() if rng is not None else random.random()
        return r < self._sample_rate

    def record_comparison(
        self,
        *,
        request_id: str,
        primary_model: str,
        shadow_model: str,
        primary_latency_ms: float,
        shadow_latency_ms: float,
        primary_cost_usd: Decimal,
        shadow_cost_usd: Decimal,
    ) -> ShadowComparison:
        comp = ShadowComparison(
            request_id=request_id,
            primary_model=primary_model,
            shadow_model=shadow_model,
            latency_delta_ms=round(shadow_latency_ms - primary_latency_ms, 2),
            cost_delta_usd=shadow_cost_usd - primary_cost_usd,
        )
        self.comparisons.append(comp)
        return comp
