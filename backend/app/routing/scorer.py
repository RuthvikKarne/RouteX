from decimal import Decimal

from app.routing.eligibility import estimate_request_cost
from app.routing.models import (
    CandidateScore,
    ModelSpec,
    RoutingConstraints,
    RoutingWeights,
)


def score_candidates(
    candidates: list[ModelSpec],
    *,
    constraints: RoutingConstraints,
    weights: RoutingWeights,
) -> list[CandidateScore]:
    """Score eligible candidates on [0.0, 1.0] and return sorted descending by final_score."""
    if not candidates:
        return []

    costs = [
        estimate_request_cost(
            m,
            input_tokens=constraints.estimated_input_tokens,
            output_tokens=constraints.estimated_output_tokens,
        )
        for m in candidates
    ]
    max_cost = max(costs) if costs else Decimal(1)
    min_cost = min(costs) if costs else Decimal(0)

    latencies = [m.expected_latency_ms for m in candidates]
    max_lat = max(latencies)
    min_lat = min(latencies)

    scored: list[CandidateScore] = []
    for model, cost in zip(candidates, costs, strict=True):
        if max_cost == min_cost:
            cost_score = 1.0
        else:
            cost_score = float((max_cost - cost) / (max_cost - min_cost))

        if max_lat == min_lat:
            latency_score = 1.0
        else:
            latency_score = (max_lat - model.expected_latency_ms) / (max_lat - min_lat)

        final_score = (
            weights.quality * model.quality_score
            + weights.cost * cost_score
            + weights.latency * latency_score
            + weights.reliability * model.reliability_score
        )

        scored.append(
            CandidateScore(
                provider=model.provider,
                model_id=model.model_id,
                quality_score=round(model.quality_score, 4),
                cost_score=round(cost_score, 4),
                latency_score=round(latency_score, 4),
                reliability_score=round(model.reliability_score, 4),
                final_score=round(final_score, 6),
            )
        )

    scored.sort(key=lambda s: s.final_score, reverse=True)
    return scored
