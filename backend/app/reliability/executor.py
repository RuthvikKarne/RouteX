import asyncio
import uuid
from collections.abc import Callable

from pydantic import BaseModel

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
    ProviderResponse,
)
from app.reliability.circuit_breaker import CircuitBreaker
from app.routing.models import CandidateScore


class AttemptRecord(BaseModel):
    """Telemetry record for a single provider/model execution attempt."""

    attempt_id: str
    sequence: int
    provider: str
    model: str
    status: str
    latency_ms: float | None = None
    error_category: ProviderErrorCategory | None = None
    error_message: str | None = None
    retryable: bool | None = None


class ExecutionResult(BaseModel):
    """Normalized result of resilient execution across retries and fallbacks."""

    request_id: str
    response: ProviderResponse
    attempts: list[AttemptRecord]
    fallback_used: bool


class AllAttemptsFailedError(Exception):
    """Raised when all eligible candidates and bounded retries fail."""

    def __init__(self, message: str, *, attempts: list[AttemptRecord]) -> None:
        super().__init__(message)
        self.attempts = attempts


class ResilientExecutor:
    """Executes a request with bounded retries, exponential backoff, circuit breaker, and fallback."""

    def __init__(
        self,
        *,
        adapter_factory: Callable[[str], BaseProviderAdapter],
        circuit_breaker: CircuitBreaker | None = None,
        max_retries_per_model: int = 1,
        base_backoff_seconds: float = 0.05,
    ) -> None:
        self._adapter_factory = adapter_factory
        self._circuit_breaker = circuit_breaker or CircuitBreaker()
        self._max_retries_per_model = max_retries_per_model
        self._base_backoff_seconds = base_backoff_seconds

    async def execute(
        self,
        *,
        request_id: str,
        base_request: ProviderRequest,
        candidates: list[CandidateScore],
    ) -> ExecutionResult:
        attempts: list[AttemptRecord] = []
        sequence = 0
        primary_model = (candidates[0].provider, candidates[0].model_id) if candidates else None

        for candidate in candidates:
            if not self._circuit_breaker.is_allowed(candidate.provider, candidate.model_id):
                continue

            adapter = self._adapter_factory(candidate.provider)
            model_request = base_request.model_copy(update={"model": candidate.model_id})

            for retry_idx in range(self._max_retries_per_model + 1):
                sequence += 1
                attempt_id = str(uuid.uuid4())
                try:
                    response = await adapter.complete(model_request)
                    self._circuit_breaker.record_success(candidate.provider, candidate.model_id)
                    attempts.append(
                        AttemptRecord(
                            attempt_id=attempt_id,
                            sequence=sequence,
                            provider=candidate.provider,
                            model=candidate.model_id,
                            status="success",
                            latency_ms=response.latency_ms,
                        )
                    )
                    fallback_used = (candidate.provider, candidate.model_id) != primary_model
                    return ExecutionResult(
                        request_id=request_id,
                        response=response,
                        attempts=attempts,
                        fallback_used=fallback_used,
                    )
                except ProviderError as exc:
                    self._circuit_breaker.record_failure(candidate.provider, candidate.model_id)
                    attempts.append(
                        AttemptRecord(
                            attempt_id=attempt_id,
                            sequence=sequence,
                            provider=candidate.provider,
                            model=candidate.model_id,
                            status="failed",
                            error_category=exc.category,
                            error_message=exc.message,
                            retryable=exc.retryable,
                        )
                    )
                    if not exc.retryable or retry_idx >= self._max_retries_per_model:
                        break
                    await asyncio.sleep(self._base_backoff_seconds * (2**retry_idx))

        raise AllAttemptsFailedError(
            f"All {len(attempts)} attempt(s) failed for request_id={request_id}",
            attempts=attempts,
        )
