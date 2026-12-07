from decimal import Decimal

from app.observability.redaction import redact_secrets
from app.observability.tracer import InMemoryTraceSink, ObservabilityService, TraceEvent


class _BrokenSink:
    def emit(self, event: TraceEvent) -> None:
        raise RuntimeError("Langfuse unreachable")


def test_redact_secrets_scrubs_api_keys_and_bearer_tokens() -> None:
    raw = "Authorization: Bearer abcdef1234567890 and key sk-proj-1234567890abcdef"
    redacted = redact_secrets(raw)
    assert "abcdef1234567890" not in redacted
    assert "sk-proj-1234567890abcdef" not in redacted
    assert "[REDACTED]" in redacted


def test_observability_service_records_sanitized_trace() -> None:
    sink = InMemoryTraceSink()
    service = ObservabilityService(sink=sink)
    event = TraceEvent(
        request_id="req-200",
        attempt_id="att-1",
        provider="openai",
        model="gpt-4o-mini",
        policy_id="deterministic-default",
        policy_version="1.0.0",
        routing_explanation="Selected openai/gpt-4o-mini with key sk-1234567890abcdef",
        input_tokens=10,
        output_tokens=5,
        estimated_cost_usd=Decimal("0.00000450"),
        latency_ms=42.5,
        fallback_used=False,
    )
    service.record_trace(event)
    assert len(sink.events) == 1
    assert "sk-1234567890abcdef" not in sink.events[0].routing_explanation


def test_observability_service_isolates_sink_failures() -> None:
    service = ObservabilityService(sink=_BrokenSink())
    event = TraceEvent(
        request_id="req-201",
        provider="gemini",
        model="gemini-2.0-flash",
        policy_id="deterministic-default",
        policy_version="1.0.0",
        routing_explanation="Selected gemini/gemini-2.0-flash",
    )
    # Must not raise
    service.record_trace(event)
