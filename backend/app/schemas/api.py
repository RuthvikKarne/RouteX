from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.adapters.base import ChatMessage, TokenUsage
from app.evaluation.benchmark import PolicyBenchmarkSummary
from app.reliability.executor import AttemptRecord
from app.routing.models import ModelSpec, RoutingConstraints, RoutingDecision


class RoutePreviewRequest(BaseModel):
    prompt: str = Field(min_length=1)
    constraints: RoutingConstraints | None = None


class ChatCompletionRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1)
    constraints: RoutingConstraints | None = None
    policy_id: Literal["deterministic-default", "adaptive-ucb1"] = "deterministic-default"
    user_id: str = "default-user"


class ChatCompletionResponse(BaseModel):
    request_id: str
    provider: str
    model: str
    content: str
    finish_reason: str | None = None
    usage: TokenUsage
    estimated_cost_usd: Decimal
    latency_ms: float
    fallback_used: bool
    routing_decision: RoutingDecision
    attempts: list[AttemptRecord]


class RequestRecordResponse(BaseModel):
    request_id: str
    user_id: str
    provider: str
    model: str
    status: str
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: Decimal
    latency_ms: float
    fallback_used: bool
    routing_decision: RoutingDecision
    attempts: list[AttemptRecord]
    created_at: datetime


class ProviderSummary(BaseModel):
    name: str
    models_count: int
    healthy_models_count: int


class AnalyticsOverviewResponse(BaseModel):
    total_requests: int
    total_cost_usd: Decimal
    avg_latency_ms: float
    success_rate: float
    fallback_rate: float


class EvaluationRunRequest(BaseModel):
    item_id: str
    response_content: str


class BenchmarkRunRequest(BaseModel):
    baseline_provider: str = "anthropic"
    baseline_model: str = "claude-3-5-haiku-latest"


class BenchmarkRunResponse(BaseModel):
    benchmark_run_id: str
    baseline: PolicyBenchmarkSummary
    routed: PolicyBenchmarkSummary
    adaptive: PolicyBenchmarkSummary | None = None


class ModelsListResponse(BaseModel):
    models: list[ModelSpec]
