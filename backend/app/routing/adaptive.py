import math
from dataclasses import dataclass, field

from app.routing.classifier import classify_task, estimate_complexity
from app.routing.eligibility import evaluate_eligibility
from app.routing.models import (
    CandidateScore,
    ModelSpec,
    RoutingConstraints,
    RoutingDecision,
    TaskCategory,
)
from app.routing.registry import ModelRegistry


@dataclass
class ArmStats:
    """Running reward statistics for a (context, provider, model_id) arm."""

    pulls: int = 0
    total_reward: float = 0.0

    @property
    def mean_reward(self) -> float:
        return self.total_reward / self.pulls if self.pulls > 0 else 0.0


@dataclass
class AdaptivePolicyState:
    """Versioned snapshot of bandit statistics for rollback support."""

    version: str
    exploration_c: float = 1.0
    min_quality_threshold: float = 0.6
    arms: dict[tuple[str, str, str], ArmStats] = field(default_factory=dict)


def complexity_bucket(score: float) -> str:
    if score < 0.35:
        return "low"
    if score < 0.70:
        return "medium"
    return "high"


def compute_reward(
    *,
    quality_score: float,
    cost_efficiency: float,
    latency_score: float,
    min_quality_threshold: float = 0.6,
) -> float:
    """Compute bounded reward in [0.0, 1.0]; penalize outputs below quality threshold."""
    if quality_score < min_quality_threshold:
        return 0.0
    reward = 0.55 * quality_score + 0.25 * cost_efficiency + 0.20 * latency_score
    return round(max(0.0, min(1.0, reward)), 6)


class AdaptiveRouter:
    """Contextual UCB1 bandit router that strictly respects hard eligibility constraints."""

    def __init__(
        self,
        *,
        registry: ModelRegistry | None = None,
        policy_version: str = "adaptive-v1",
        exploration_c: float = 1.0,
        min_quality_threshold: float = 0.6,
    ) -> None:
        self._registry = registry or ModelRegistry()
        self._state = AdaptivePolicyState(
            version=policy_version,
            exploration_c=exploration_c,
            min_quality_threshold=min_quality_threshold,
        )
        self._history: list[AdaptivePolicyState] = []

    @property
    def policy_version(self) -> str:
        return self._state.version

    @property
    def min_quality_threshold(self) -> float:
        return self._state.min_quality_threshold

    def snapshot_and_bump(self, new_version: str) -> None:
        """Save current policy state for rollback and bump version."""
        cloned_arms = {
            k: ArmStats(pulls=v.pulls, total_reward=v.total_reward)
            for k, v in self._state.arms.items()
        }
        self._history.append(
            AdaptivePolicyState(
                version=self._state.version,
                exploration_c=self._state.exploration_c,
                min_quality_threshold=self._state.min_quality_threshold,
                arms=cloned_arms,
            )
        )
        self._state.version = new_version

    def rollback(self) -> str:
        """Restore the most recent saved policy state."""
        if not self._history:
            raise ValueError("No previous policy version available for rollback.")
        self._state = self._history.pop()
        return self._state.version

    def record_outcome(
        self,
        *,
        task_category: TaskCategory,
        complexity_score: float,
        provider: str,
        model_id: str,
        reward: float,
    ) -> None:
        ctx = f"{task_category.value}:{complexity_bucket(complexity_score)}"
        key = (ctx, provider, model_id)
        arm = self._state.arms.setdefault(key, ArmStats())
        arm.pulls += 1
        arm.total_reward += reward

    def route(
        self,
        prompt: str,
        *,
        constraints: RoutingConstraints | None = None,
    ) -> RoutingDecision:
        active_constraints = constraints or RoutingConstraints()
        task_category = classify_task(prompt)
        complexity_score = estimate_complexity(
            prompt,
            estimated_input_tokens=active_constraints.estimated_input_tokens,
            task_category=task_category,
        )
        ctx = f"{task_category.value}:{complexity_bucket(complexity_score)}"

        all_models = self._registry.list_models()
        eligible_models, eligibility_results = evaluate_eligibility(
            all_models,
            task_category=task_category,
            constraints=active_constraints,
        )
        if not eligible_models:
            raise ValueError("No eligible model satisfies the routing constraints.")

        total_ctx_pulls = sum(
            self._state.arms.get((ctx, m.provider, m.model_id), ArmStats()).pulls
            for m in eligible_models
        )

        scored: list[CandidateScore] = []
        for m in eligible_models:
            ucb = self._ucb_score(ctx, m, total_ctx_pulls)
            scored.append(
                CandidateScore(
                    provider=m.provider,
                    model_id=m.model_id,
                    quality_score=round(m.quality_score, 4),
                    cost_score=0.0,
                    latency_score=0.0,
                    reliability_score=round(m.reliability_score, 4),
                    final_score=round(ucb, 6),
                )
            )

        scored.sort(key=lambda s: s.final_score, reverse=True)
        winner = scored[0]

        return RoutingDecision(
            selected_provider=winner.provider,
            selected_model=winner.model_id,
            task_category=task_category,
            complexity_score=complexity_score,
            policy_id="adaptive-ucb1",
            policy_version=self._state.version,
            eligibility_results=eligibility_results,
            candidate_scores=scored,
            explanation=(
                f"Adaptive UCB1 selected {winner.provider}/{winner.model_id} "
                f"for context='{ctx}' (ucb={winner.final_score:.4f})."
            ),
        )

    def _ucb_score(self, ctx: str, model: ModelSpec, total_ctx_pulls: int) -> float:
        arm = self._state.arms.get((ctx, model.provider, model.model_id))
        if arm is None or arm.pulls == 0:
            # Unexplored eligible arm gets priority exploration
            return 1.0 + model.quality_score
        bonus = self._state.exploration_c * math.sqrt(
            (2.0 * math.log(max(total_ctx_pulls, 1))) / arm.pulls
        )
        return arm.mean_reward + bonus
