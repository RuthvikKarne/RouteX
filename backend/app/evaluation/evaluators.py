import json

from pydantic import BaseModel, Field

from app.evaluation.dataset import BenchmarkItem


class EvaluationResult(BaseModel):
    """Deterministic evaluation result for one benchmark item."""

    item_id: str
    quality_score: float = Field(ge=0.0, le=1.0)
    passed: bool
    checks: dict[str, bool]


def evaluate_response(item: BenchmarkItem, content: str) -> EvaluationResult:
    """Evaluate response quality deterministically without external LLM judge calls."""
    checks: dict[str, bool] = {"non_empty": bool(content.strip())}

    if item.expected_substrings:
        checks["expected_substrings"] = all(
            sub.lower() in content.lower() for sub in item.expected_substrings
        )

    if item.require_json:
        try:
            json.loads(content)
            checks["valid_json"] = True
        except json.JSONDecodeError:
            checks["valid_json"] = False

    passed_count = sum(1 for v in checks.values() if v)
    score = round(passed_count / len(checks), 4)
    return EvaluationResult(
        item_id=item.item_id,
        quality_score=score,
        passed=all(checks.values()),
        checks=checks,
    )
