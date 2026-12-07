"""Multi-trial UCB1 vs. Deterministic statistical study."""

from __future__ import annotations

import asyncio
import random
from statistics import mean, stdev

from app.adapters.base import BaseProviderAdapter, ChatMessage, ProviderRequest, ProviderResponse
from app.evaluation.datasets import DATASET_V1_100
from app.routing.adaptive import AdaptiveRouter
from app.routing.engine import RoutingEngine


class StudyAdapter(BaseProviderAdapter):
    def __init__(self, provider: str, rng: random.Random) -> None:
        self.provider_name = provider
        self._rng = rng

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        base_lat = 18.0 if self.provider_name in {"groq", "gemini"} else 35.0
        lat = max(5.0, base_lat + self._rng.gauss(0.0, 4.0))
        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content="def solution(): return True # key summary bullet use when",
            finish_reason="stop",
            usage={"input_tokens": 50, "output_tokens": 30},
            latency_ms=lat,
        )


def percentile(values: list[float], p: float) -> float:
    s = sorted(values)
    idx = min(len(s) - 1, int(len(s) * p))
    return s[idx]


async def run_study(trials: int = 5) -> None:
    print(f"=== Multi-Trial UCB1 Study ({trials} trials x {len(DATASET_V1_100)} prompts) ===")
    for name in ("deterministic", "adaptive-ucb1"):
        trial_p50: list[float] = []
        trial_p95: list[float] = []
        for t in range(trials):
            rng = random.Random(100 + t)
            router = AdaptiveRouter() if name == "adaptive-ucb1" else RoutingEngine()
            lats: list[float] = []
            for item in DATASET_V1_100:
                d = router.route(item.prompt)
                adapter = StudyAdapter(d.selected_provider, rng)
                resp = await adapter.complete(
                    ProviderRequest(model=d.selected_model, messages=[ChatMessage(role="user", content=item.prompt)])
                )
                lats.append(resp.latency_ms)
                if isinstance(router, AdaptiveRouter):
                    reward = max(0.1, 1.0 - resp.latency_ms / 100.0)
                    router.record_outcome(
                        task_category=d.task_category,
                        complexity_score=d.complexity_score,
                        provider=d.selected_provider,
                        model_id=d.selected_model,
                        reward=reward,
                    )
            trial_p50.append(percentile(lats, 0.50))
            trial_p95.append(percentile(lats, 0.95))
        print(
            f"  {name:<14} | P50={mean(trial_p50):5.2f}±{stdev(trial_p50):4.2f} ms | "
            f"P95={mean(trial_p95):5.2f}±{stdev(trial_p95):4.2f} ms"
        )


if __name__ == "__main__":
    asyncio.run(run_study())
