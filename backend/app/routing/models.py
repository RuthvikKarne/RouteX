from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class TaskCategory(StrEnum):
    """Supported deterministic task categories."""

    GENERAL = "general"
    CODING = "coding"
    REASONING = "reasoning"
    MATH = "math"
    SUMMARIZATION = "summarization"
    EXTRACTION = "extraction"
    CREATIVE = "creative"


class RoutingConstraints(BaseModel):
    """Hard constraints enforced before candidate scoring."""

    max_cost_usd: Decimal | None = Field(default=None, gt=Decimal(0))
    max_latency_ms: float | None = Field(default=None, gt=0.0)
    required_capabilities: set[str] = Field(default_factory=set)
    allowed_providers: set[str] | None = None
    estimated_input_tokens: int = Field(default=0, ge=0)
    estimated_output_tokens: int = Field(default=512, ge=1)


class ModelSpec(BaseModel):
    """Model metadata used by the routing engine."""

    provider: str
    model_id: str
    display_name: str
    capabilities: set[str]
    context_window: int = Field(gt=0)
    input_cost_per_1m: Decimal = Field(ge=Decimal(0))
    output_cost_per_1m: Decimal = Field(ge=Decimal(0))
    expected_latency_ms: float = Field(gt=0.0)
    quality_score: float = Field(ge=0.0, le=1.0)
    reliability_score: float = Field(ge=0.0, le=1.0)
    enabled: bool = True
    healthy: bool = True


class RoutingWeights(BaseModel):
    """Versioned scoring weights (must sum to 1.0)."""

    quality: float = Field(default=0.45, ge=0.0, le=1.0)
    cost: float = Field(default=0.25, ge=0.0, le=1.0)
    latency: float = Field(default=0.15, ge=0.0, le=1.0)
    reliability: float = Field(default=0.15, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_sum(self) -> "RoutingWeights":
        total = self.quality + self.cost + self.latency + self.reliability
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"RoutingWeights must sum to 1.0, got {total:.6f}")
        return self


class CandidateEligibility(BaseModel):
    """Eligibility result for one candidate model."""

    provider: str
    model_id: str
    eligible: bool
    reasons: list[str] = Field(default_factory=list)


class CandidateScore(BaseModel):
    """Normalized component scores and final weighted score."""

    provider: str
    model_id: str
    quality_score: float
    cost_score: float
    latency_score: float
    reliability_score: float
    final_score: float


class RoutingDecision(BaseModel):
    """Complete, explainable routing decision."""

    selected_provider: str
    selected_model: str
    task_category: TaskCategory
    complexity_score: float = Field(ge=0.0, le=1.0)
    policy_id: str
    policy_version: str
    eligibility_results: list[CandidateEligibility]
    candidate_scores: list[CandidateScore]
    explanation: str
