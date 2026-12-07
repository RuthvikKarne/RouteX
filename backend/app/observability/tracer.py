import logging
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel, Field

from app.observability.redaction import redact_secrets

logger = logging.getLogger(__name__)


class TraceEvent(BaseModel):
    """Normalized observability event for a routed request."""

    request_id: str
    attempt_id: str | None = None
    provider: str
    model: str
    policy_id: str
    policy_version: str
    routing_explanation: str
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: Decimal = Decimal(0)
    latency_ms: float = 0.0
    fallback_used: bool = False
    error_category: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TraceSink(Protocol):
    """Protocol for observability backends (e.g., Langfuse, in-memory, logger)."""

    def emit(self, event: TraceEvent) -> None: ...


class InMemoryTraceSink:
    """In-memory sink for testing and local inspection."""

    def __init__(self) -> None:
        self.events: list[TraceEvent] = []

    def emit(self, event: TraceEvent) -> None:
        self.events.append(event)


class ObservabilityService:
    """Non-blocking observability service that redacts secrets and isolates sink failures."""

    def __init__(self, *, sink: TraceSink | None = None) -> None:
        self._sink = sink

    def record_trace(self, event: TraceEvent) -> None:
        """Emit a trace event; never raise if the observability backend fails."""
        sanitized = event.model_copy(
            update={"routing_explanation": redact_secrets(event.routing_explanation)}
        )
        if self._sink is None:
            logger.info(
                "trace request_id=%s provider=%s model=%s latency_ms=%.2f fallback=%s",
                sanitized.request_id,
                sanitized.provider,
                sanitized.model,
                sanitized.latency_ms,
                sanitized.fallback_used,
            )
            return

        try:
            self._sink.emit(sanitized)
        except Exception:
            logger.warning(
                "Observability sink failed for request_id=%s; continuing gateway execution.",
                sanitized.request_id,
                exc_info=True,
            )
