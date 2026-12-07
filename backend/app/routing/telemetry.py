from app.reliability.executor import AttemptRecord
from app.routing.registry import ModelRegistry


class TelemetryUpdater:
    """Updates ModelRegistry latency and reliability scores from live AttemptRecord telemetry."""

    def __init__(self, registry: ModelRegistry, *, alpha: float = 0.2) -> None:
        self._registry = registry
        self._alpha = alpha

    def update_from_attempt(self, attempt: AttemptRecord) -> None:
        model = self._registry.get_model(attempt.provider, attempt.model)
        if model is None:
            return

        if attempt.status == "success":
            model.reliability_score = round(
                (1.0 - self._alpha) * model.reliability_score + self._alpha * 1.0,
                4,
            )
            if attempt.latency_ms is not None:
                model.expected_latency_ms = round(
                    (1.0 - self._alpha) * model.expected_latency_ms + self._alpha * attempt.latency_ms,
                    2,
                )
        else:
            model.reliability_score = round(
                (1.0 - self._alpha) * model.reliability_score + self._alpha * 0.0,
                4,
            )
