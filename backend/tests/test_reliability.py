import pytest

from app.adapters.base import (
    BaseProviderAdapter,
    ChatMessage,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.reliability.circuit_breaker import CircuitBreaker, CircuitState
from app.reliability.executor import AllAttemptsFailedError, ResilientExecutor
from app.routing.models import CandidateScore


class _FakeAdapter(BaseProviderAdapter):
    def __init__(self, provider_name: str, outcomes: list[ProviderResponse | ProviderError]) -> None:
        self.provider_name = provider_name
        self._outcomes = list(outcomes)
        self.calls = 0

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        self.calls += 1
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, ProviderError):
            raise outcome
        return outcome


def _ok_response(provider: str, model: str) -> ProviderResponse:
    return ProviderResponse(
        provider=provider,
        model=model,
        content="ok",
        finish_reason="stop",
        usage=TokenUsage(input_tokens=5, output_tokens=2, total_tokens=7),
        latency_ms=12.0,
    )


def _candidates() -> list[CandidateScore]:
    return [
        CandidateScore(
            provider="openai",
            model_id="gpt-4o-mini",
            quality_score=0.8,
            cost_score=0.8,
            latency_score=0.8,
            reliability_score=0.98,
            final_score=0.85,
        ),
        CandidateScore(
            provider="gemini",
            model_id="gemini-2.0-flash",
            quality_score=0.82,
            cost_score=0.9,
            latency_score=0.9,
            reliability_score=0.97,
            final_score=0.83,
        ),
    ]


def _base_request() -> ProviderRequest:
    return ProviderRequest(
        model="placeholder",
        messages=[ChatMessage(role="user", content="hello")],
    )


@pytest.mark.asyncio
async def test_retries_retryable_error_and_succeeds() -> None:
    openai_adapter = _FakeAdapter(
        "openai",
        [
            ProviderError(
                message="rate limited",
                category=ProviderErrorCategory.RATE_LIMITED,
                provider="openai",
                model="gpt-4o-mini",
                status_code=429,
                retryable=True,
            ),
            _ok_response("openai", "gpt-4o-mini"),
        ],
    )
    executor = ResilientExecutor(
        adapter_factory=lambda _: openai_adapter,
        max_retries_per_model=1,
        base_backoff_seconds=0.001,
    )
    result = await executor.execute(
        request_id="req-1",
        base_request=_base_request(),
        candidates=_candidates(),
    )
    assert result.response.provider == "openai"
    assert result.fallback_used is False
    assert len(result.attempts) == 2
    assert result.attempts[0].status == "failed"
    assert result.attempts[1].status == "success"
    assert result.attempts[0].attempt_id != result.attempts[1].attempt_id


@pytest.mark.asyncio
async def test_does_not_retry_non_retryable_error_and_falls_back() -> None:
    openai_adapter = _FakeAdapter(
        "openai",
        [
            ProviderError(
                message="bad key",
                category=ProviderErrorCategory.AUTHENTICATION,
                provider="openai",
                model="gpt-4o-mini",
                status_code=401,
                retryable=False,
            )
        ],
    )
    gemini_adapter = _FakeAdapter("gemini", [_ok_response("gemini", "gemini-2.0-flash")])
    adapters = {"openai": openai_adapter, "gemini": gemini_adapter}

    executor = ResilientExecutor(
        adapter_factory=lambda p: adapters[p],
        max_retries_per_model=2,
        base_backoff_seconds=0.001,
    )
    result = await executor.execute(
        request_id="req-2",
        base_request=_base_request(),
        candidates=_candidates(),
    )
    assert openai_adapter.calls == 1
    assert result.response.provider == "gemini"
    assert result.fallback_used is True
    assert len(result.attempts) == 2


@pytest.mark.asyncio
async def test_all_attempts_failed_raises_with_history() -> None:
    err = ProviderError(
        message="unavailable",
        category=ProviderErrorCategory.PROVIDER_UNAVAILABLE,
        provider="openai",
        model="gpt-4o-mini",
        status_code=503,
        retryable=False,
    )
    adapters = {
        "openai": _FakeAdapter("openai", [err]),
        "gemini": _FakeAdapter("gemini", [err]),
    }
    executor = ResilientExecutor(
        adapter_factory=lambda p: adapters[p],
        max_retries_per_model=0,
    )
    with pytest.raises(AllAttemptsFailedError) as exc_info:
        await executor.execute(
            request_id="req-3",
            base_request=_base_request(),
            candidates=_candidates(),
        )
    assert len(exc_info.value.attempts) == 2


def test_circuit_breaker_opens_and_recovers() -> None:
    now = 100.0
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_seconds=10.0, clock=lambda: now)

    assert cb.state("openai", "gpt-4o-mini") == CircuitState.CLOSED
    cb.record_failure("openai", "gpt-4o-mini")
    assert cb.is_allowed("openai", "gpt-4o-mini") is True

    cb.record_failure("openai", "gpt-4o-mini")
    assert cb.state("openai", "gpt-4o-mini") == CircuitState.OPEN
    assert cb.is_allowed("openai", "gpt-4o-mini") is False

    now = 111.0
    assert cb.state("openai", "gpt-4o-mini") == CircuitState.HALF_OPEN
    assert cb.is_allowed("openai", "gpt-4o-mini") is True

    cb.record_success("openai", "gpt-4o-mini")
    assert cb.state("openai", "gpt-4o-mini") == CircuitState.CLOSED
