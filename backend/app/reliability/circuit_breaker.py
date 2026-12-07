import time
from collections.abc import Callable
from enum import StrEnum


class CircuitState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    """Per-model circuit breaker to prevent cascading calls to unhealthy endpoints."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        recovery_timeout_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._failure_threshold = failure_threshold
        self._recovery_timeout_seconds = recovery_timeout_seconds
        self._clock = clock
        self._failures: dict[str, int] = {}
        self._opened_at: dict[str, float] = {}

    @staticmethod
    def _key(provider: str, model: str) -> str:
        return f"{provider}:{model}"

    def state(self, provider: str, model: str) -> CircuitState:
        key = self._key(provider, model)
        opened_at = self._opened_at.get(key)
        if opened_at is None:
            return CircuitState.CLOSED
        if (self._clock() - opened_at) >= self._recovery_timeout_seconds:
            return CircuitState.HALF_OPEN
        return CircuitState.OPEN

    def is_allowed(self, provider: str, model: str) -> bool:
        return self.state(provider, model) != CircuitState.OPEN

    def record_success(self, provider: str, model: str) -> None:
        key = self._key(provider, model)
        self._failures.pop(key, None)
        self._opened_at.pop(key, None)

    def record_failure(self, provider: str, model: str) -> None:
        key = self._key(provider, model)
        count = self._failures.get(key, 0) + 1
        self._failures[key] = count
        if count >= self._failure_threshold:
            self._opened_at[key] = self._clock()
