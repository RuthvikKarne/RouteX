"""Run a provider-free RouteX routing benchmark.

Example:
    python -m scripts.run_performance_benchmark --samples 100 --failure-rate 0.05
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from app.adapters.base import BaseProviderAdapter
from app.cost.models import PricingSnapshot
from app.evaluation.benchmark import BenchmarkRunner
from app.evaluation.simulation import (
    SimulatedProviderAdapter,
    build_performance_dataset,
)
from app.routing.adaptive import AdaptiveRouter
from app.routing.engine import RoutingEngine
from app.routing.registry import ModelRegistry


def build_runner(failure_rate: float) -> BenchmarkRunner:
    registry = ModelRegistry()
    models = registry.list_models()
    snapshots = {
        (model.provider, model.model_id): PricingSnapshot(
            version="synthetic-2026-12",
            provider=model.provider,
            model_id=model.model_id,
            input_cost_per_1m=model.input_cost_per_1m,
            output_cost_per_1m=model.output_cost_per_1m,
        )
        for model in models
    }
    adapters: dict[str, BaseProviderAdapter] = {}

    def adapter_factory(provider: str) -> BaseProviderAdapter:
        if provider not in adapters:
            adapters[provider] = SimulatedProviderAdapter(
                provider, failure_rate=failure_rate
            )
        return adapters[provider]

    return BenchmarkRunner(
        adapter_factory=adapter_factory,
        pricing_snapshots=snapshots,
    )


async def run(samples: int, failure_rate: float) -> dict[str, Any]:
    dataset = build_performance_dataset(samples)
    runner = build_runner(failure_rate)

    static_model = ModelRegistry().get_model("groq", "llama-3.1-8b-instant")
    if static_model is None:
        raise RuntimeError("Configured static baseline model is missing")

    static = await runner.run_static_baseline(
        dataset=dataset,
        provider=static_model.provider,
        model_id=static_model.model_id,
    )
    deterministic = await runner.run_routing_policy(
        dataset=dataset,
        engine=RoutingEngine(),
        policy_name="deterministic-rule-based",
    )
    adaptive = await runner.run_adaptive_policy(
        dataset=dataset,
        router=AdaptiveRouter(),
    )

    return {
        "notice": (
            "SIMULATION ONLY: latency, failures and pricing are synthetic. "
            "Do not interpret these values as live provider measurements."
        ),
        "configuration": {
            "dataset": dataset.name,
            "dataset_version": dataset.version,
            "samples": samples,
            "failure_rate": failure_rate,
            "provider_calls": "simulated; no external LLM API calls",
        },
        "results": {
            "static_baseline": static.model_dump(mode="json"),
            "deterministic": deterministic.model_dump(mode="json"),
            "adaptive_ucb1": adaptive.model_dump(mode="json"),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=100)
    parser.add_argument("--failure-rate", type=float, default=0.05)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    if args.samples < 4:
        parser.error("--samples must be at least 4")
    if not 0.0 <= args.failure_rate <= 1.0:
        parser.error("--failure-rate must be between 0 and 1")

    report = asyncio.run(run(args.samples, args.failure_rate))
    rendered = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Benchmark report written to {args.output}")
    print(rendered)


if __name__ == "__main__":
    main()
