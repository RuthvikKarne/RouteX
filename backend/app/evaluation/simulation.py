"""Deterministic, provider-free simulation utilities for RouteX benchmarks.

These adapters are for repeatable engineering experiments only. Their latency,
quality and failure characteristics are synthetic and must not be presented as
measurements of real provider performance.
"""
from __future__ import annotations

import hashlib

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.evaluation.dataset import BenchmarkDataset, BenchmarkItem
from app.routing.models import TaskCategory
from app.routing.registry import ModelRegistry


def build_performance_dataset(sample_size: int = 100) -> BenchmarkDataset:
    """Build a balanced, deterministic dataset with four task categories."""
    if sample_size < 4:
        raise ValueError("sample_size must be at least 4")

    templates = [
        (
            TaskCategory.CODING,
            "Write a Python function to add two numbers. Benchmark case {index}.",
            ["def "],
            False,
        ),
        (
            TaskCategory.MATH,
            "Calculate 12 * 12. Benchmark case {index}.",
            ["144"],
            False,
        ),
        (
            TaskCategory.EXTRACTION,
            "Extract name and role as JSON: Alice is an Engineer. Benchmark case {index}.",
            [],
            True,
        ),
        (
            TaskCategory.SUMMARIZATION,
            "Summarize: RouteX routes LLM requests based on cost and quality. Benchmark case {index}.",
            ["RouteX"],
            False,
        ),
    ]
    items = []
    for index in range(sample_size):
        category, prompt, expected, require_json = templates[index % len(templates)]
        items.append(
            BenchmarkItem(
                item_id=f"perf-{index + 1:04d}",
                prompt=prompt.format(index=index + 1),
                expected_category=category,
                expected_substrings=expected,
                require_json=require_json,
            )
        )
    return BenchmarkDataset(
        name="routex-performance-simulation",
        version="1.0.0",
        items=items,
    )


class SimulatedProviderAdapter(BaseProviderAdapter):
    """Provider adapter with stable synthetic latency and failure injection."""

    def __init__(self, provider_name: str, *, failure_rate: float = 0.0) -> None:
        if not 0.0 <= failure_rate <= 1.0:
            raise ValueError("failure_rate must be between 0 and 1")
        self.provider_name = provider_name
        self.failure_rate = failure_rate
        self._models = {
            model.model_id: model
            for model in ModelRegistry().list_models()
            if model.provider == provider_name
        }

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        model = self._models.get(request.model)
        if model is None:
            raise ProviderError(
                message=f"Unknown simulated model: {request.model}",
                category=ProviderErrorCategory.INVALID_REQUEST,
                provider=self.provider_name,
                model=request.model,
                retryable=False,
            )

        prompt = request.messages[-1].content
        item_id = prompt.rsplit("Benchmark case ", 1)[-1]
        digest = hashlib.sha256(
            f"{self.provider_name}:{item_id}".encode("utf-8")
        ).digest()
        failure_value = int.from_bytes(digest[:8], "big") / (2**64 - 1)
        if failure_value < self.failure_rate:
            raise ProviderError(
                message="Deterministic simulated provider outage",
                category=ProviderErrorCategory.PROVIDER_UNAVAILABLE,
                provider=self.provider_name,
                model=request.model,
                retryable=True,
            )

        lowered = prompt.lower()
        if "python function" in lowered:
            content = "def add(a, b):\n    return a + b"
        elif "12 * 12" in lowered:
            content = "144"
        elif "as json" in lowered:
            content = '{"name": "Alice", "role": "Engineer"}'
        else:
            content = "RouteX routes LLM requests efficiently using cost and quality."

        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content=content,
            finish_reason="stop",
            usage=TokenUsage(input_tokens=32, output_tokens=16, total_tokens=48),
            latency_ms=model.expected_latency_ms,
        )
