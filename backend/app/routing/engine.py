from app.routing.classifier import classify_task, estimate_complexity
from app.routing.eligibility import evaluate_eligibility
from app.routing.models import RoutingConstraints, RoutingDecision, RoutingWeights
from app.routing.registry import ModelRegistry
from app.routing.scorer import score_candidates


class NoEligibleModelError(Exception):
    """Raised when no model satisfies all hard routing constraints."""


class RoutingEngine:
    """Deterministic multi-stage routing engine."""

    def __init__(
        self,
        *,
        registry: ModelRegistry | None = None,
        weights: RoutingWeights | None = None,
        policy_id: str = "deterministic-default",
        policy_version: str = "1.0.0",
    ) -> None:
        self._registry = registry or ModelRegistry()
        self._weights = weights or RoutingWeights()
        self._policy_id = policy_id
        self._policy_version = policy_version

    def route(
        self,
        prompt: str,
        *,
        constraints: RoutingConstraints | None = None,
    ) -> RoutingDecision:
        """Execute Stage A (analysis) -> Stage B (eligibility) -> Stage C (scoring) -> Stage D (decision)."""
        active_constraints = constraints or RoutingConstraints()

        # Stage A: Request analysis
        task_category = classify_task(prompt)
        complexity_score = estimate_complexity(
            prompt,
            estimated_input_tokens=active_constraints.estimated_input_tokens,
            task_category=task_category,
        )

        # Stage B: Eligibility filtering (hard constraints before scoring)
        all_models = self._registry.list_models()
        eligible_models, eligibility_results = evaluate_eligibility(
            all_models,
            task_category=task_category,
            constraints=active_constraints,
        )
        if not eligible_models:
            raise NoEligibleModelError("No eligible model satisfies the routing constraints.")

        # Stage C: Scoring
        candidate_scores = score_candidates(
            eligible_models,
            constraints=active_constraints,
            weights=self._weights,
        )
        winner = candidate_scores[0]

        # Stage D: Decision explanation
        explanation = (
            f"Selected {winner.provider}/{winner.model_id} for task='{task_category.value}' "
            f"(complexity={complexity_score:.2f}, final_score={winner.final_score:.4f}) "
            f"from {len(eligible_models)}/{len(all_models)} eligible models."
        )

        return RoutingDecision(
            selected_provider=winner.provider,
            selected_model=winner.model_id,
            task_category=task_category,
            complexity_score=complexity_score,
            policy_id=self._policy_id,
            policy_version=self._policy_version,
            eligibility_results=eligibility_results,
            candidate_scores=candidate_scores,
            explanation=explanation,
        )
