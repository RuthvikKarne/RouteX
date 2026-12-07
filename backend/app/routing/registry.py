from decimal import Decimal

from app.routing.models import ModelSpec


class ModelRegistry:
    """In-memory registry of available models and their capabilities/pricing."""

    def __init__(self, models: list[ModelSpec] | None = None) -> None:
        self._models: list[ModelSpec] = models if models is not None else default_models()

    def list_models(self) -> list[ModelSpec]:
        return list(self._models)

    def get_model(self, provider: str, model_id: str) -> ModelSpec | None:
        for m in self._models:
            if m.provider == provider and m.model_id == model_id:
                return m
        return None


def default_models() -> list[ModelSpec]:
    """Default configurable model catalog."""
    return [
        ModelSpec(
            provider="openai",
            model_id="gpt-4o-mini",
            display_name="GPT-4o Mini",
            capabilities={"general", "coding", "summarization", "extraction", "creative", "math", "reasoning"},
            context_window=128000,
            input_cost_per_1m=Decimal("0.15"),
            output_cost_per_1m=Decimal("0.60"),
            expected_latency_ms=650.0,
            quality_score=0.80,
            reliability_score=0.98,
        ),
        ModelSpec(
            provider="gemini",
            model_id="gemini-2.0-flash",
            display_name="Gemini 2.0 Flash",
            capabilities={"general", "coding", "summarization", "extraction", "creative", "math", "reasoning"},
            context_window=1000000,
            input_cost_per_1m=Decimal("0.10"),
            output_cost_per_1m=Decimal("0.40"),
            expected_latency_ms=550.0,
            quality_score=0.82,
            reliability_score=0.97,
        ),
        ModelSpec(
            provider="anthropic",
            model_id="claude-3-5-haiku-latest",
            display_name="Claude 3.5 Haiku",
            capabilities={"general", "coding", "summarization", "extraction", "creative", "reasoning"},
            context_window=200000,
            input_cost_per_1m=Decimal("0.80"),
            output_cost_per_1m=Decimal("4.00"),
            expected_latency_ms=700.0,
            quality_score=0.85,
            reliability_score=0.98,
        ),
        ModelSpec(
            provider="groq",
            model_id="llama-3.1-8b-instant",
            display_name="Llama 3.1 8B Instant (Groq)",
            capabilities={"general", "coding", "summarization", "extraction", "creative", "math", "reasoning"},
            context_window=131072,
            input_cost_per_1m=Decimal("0.59"),
            output_cost_per_1m=Decimal("0.79"),
            expected_latency_ms=250.0,
            quality_score=0.84,
            reliability_score=0.97,
        ),
        ModelSpec(
            provider="nvidia",
            model_id="nvidia/nemotron-3.5-lightning-30b-a3b",
            display_name="Nemotron 3.5 Lightning 30B (NVIDIA NIM)",
            capabilities={"general", "coding", "summarization", "extraction", "creative", "math", "reasoning"},
            context_window=128000,
            input_cost_per_1m=Decimal("0.50"),
            output_cost_per_1m=Decimal("0.70"),
            expected_latency_ms=600.0,
            quality_score=0.83,
            reliability_score=0.96,
        ),
    ]
