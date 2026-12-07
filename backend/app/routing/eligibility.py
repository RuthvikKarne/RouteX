from decimal import Decimal

from app.routing.models import (
    CandidateEligibility,
    ModelSpec,
    RoutingConstraints,
    TaskCategory,
)


def estimate_request_cost(
    model: ModelSpec,
    *,
    input_tokens: int,
    output_tokens: int,
) -> Decimal:
    """Compute conservative estimated cost in USD using Decimal arithmetic."""
    million = Decimal(1000000)
    input_cost = (Decimal(input_tokens) / million) * model.input_cost_per_1m
    output_cost = (Decimal(output_tokens) / million) * model.output_cost_per_1m
    return input_cost + output_cost


def evaluate_eligibility(
    models: list[ModelSpec],
    *,
    task_category: TaskCategory,
    constraints: RoutingConstraints,
) -> tuple[list[ModelSpec], list[CandidateEligibility]]:
    """Filter models against hard constraints before scoring."""
    eligible_models: list[ModelSpec] = []
    results: list[CandidateEligibility] = []

    required_caps = set(constraints.required_capabilities)
    required_caps.add(task_category.value)

    total_tokens = constraints.estimated_input_tokens + constraints.estimated_output_tokens

    for model in models:
        reasons: list[str] = []

        if not model.enabled:
            reasons.append("model is disabled")
        if not model.healthy:
            reasons.append("model is unhealthy")
        if constraints.allowed_providers is not None and model.provider not in constraints.allowed_providers:
            reasons.append(f"provider '{model.provider}' not in allowed_providers")
        missing_caps = sorted(required_caps - model.capabilities)
        if missing_caps:
            reasons.append(f"missing capabilities: {', '.join(missing_caps)}")
        if total_tokens > model.context_window:
            reasons.append(
                f"estimated tokens ({total_tokens}) exceed context_window ({model.context_window})"
            )
        if constraints.max_latency_ms is not None and model.expected_latency_ms > constraints.max_latency_ms:
            reasons.append(
                f"expected_latency_ms ({model.expected_latency_ms}) exceeds max_latency_ms ({constraints.max_latency_ms})"
            )
        if constraints.max_cost_usd is not None:
            est_cost = estimate_request_cost(
                model,
                input_tokens=constraints.estimated_input_tokens,
                output_tokens=constraints.estimated_output_tokens,
            )
            if est_cost > constraints.max_cost_usd:
                reasons.append(
                    f"estimated cost (${est_cost:.6f}) exceeds max_cost_usd (${constraints.max_cost_usd:.6f})"
                )

        is_eligible = len(reasons) == 0
        if is_eligible:
            eligible_models.append(model)
        results.append(
            CandidateEligibility(
                provider=model.provider,
                model_id=model.model_id,
                eligible=is_eligible,
                reasons=reasons,
            )
        )

    return eligible_models, results
