from collections import deque
from collections.abc import Callable
import time


class RateLimitExceededError(Exception):
    """Raised when a caller exceeds the configured request rate limit."""


class RateLimiter:
    """In-memory sliding-window rate limiter per subject (user_id or key_id)."""

    def __init__(
        self,
        *,
        max_requests: int = 60,
        window_seconds: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._buckets: dict[str, deque[float]] = {}

    def check(self, subject: str) -> None:
        now = self._clock()
        cutoff = now - self._window_seconds
        bucket = self._buckets.setdefault(subject, deque())
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self._max_requests:
            raise RateLimitExceededError(
                f"Rate limit exceeded for '{subject}' ({self._max_requests} req/{self._window_seconds}s)"
            )
        bucket.append(now)
