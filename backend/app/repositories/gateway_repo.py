from decimal import Decimal
import uuid

from sqlalchemy.orm import Session

from app.db.models import (
    CostRecordDB,
    EvaluationRecord,
    ModelAttempt,
    RequestRecord,
    RoutingDecisionRecord,
    TokenUsageRecord,
)
from app.evaluation.evaluators import EvaluationResult
from app.reliability.executor import AttemptRecord
from app.routing.models import RoutingDecision


class GatewayRepository:
    """Persists gateway requests, routing decisions, attempts, usage, costs, and evaluations."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def save_completed_request(
        self,
        *,
        request_id: str,
        decision: RoutingDecision,
        attempts: list[AttemptRecord],
        input_tokens: int,
        output_tokens: int,
        total_tokens: int,
        is_estimated: bool,
        total_cost_usd: Decimal,
        total_latency_ms: float,
        fallback_used: bool,
    ) -> None:
        req_uuid = uuid.UUID(request_id)
        req_row = RequestRecord(
            id=req_uuid,
            status="success",
            task_category=decision.task_category.value,
            complexity_score=decision.complexity_score,
            fallback_used=fallback_used,
            total_latency_ms=total_latency_ms,
        )
        self._db.add(req_row)

        dec_row = RoutingDecisionRecord(
            request_id=req_uuid,
            selected_provider=decision.selected_provider,
            selected_model=decision.selected_model,
            policy_id=decision.policy_id,
            policy_version=decision.policy_version,
            eligibility_results={"items": [e.model_dump() for e in decision.eligibility_results]},
            candidate_scores={"items": [s.model_dump() for s in decision.candidate_scores]},
            explanation=decision.explanation,
        )
        self._db.add(dec_row)

        last_attempt_id: uuid.UUID | None = None
        for att in attempts:
            att_uuid = uuid.UUID(att.attempt_id)
            last_attempt_id = att_uuid
            self._db.add(
                ModelAttempt(
                    id=att_uuid,
                    request_id=req_uuid,
                    sequence=att.sequence,
                    provider=att.provider,
                    model_id=att.model,
                    status=att.status,
                    latency_ms=att.latency_ms,
                    error_category=att.error_category.value if att.error_category else None,
                    error_message=att.error_message,
                )
            )

        if last_attempt_id is not None:
            self._db.add(
                TokenUsageRecord(
                    request_id=req_uuid,
                    attempt_id=last_attempt_id,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens,
                    is_estimated=is_estimated,
                )
            )

        self._db.add(
            CostRecordDB(
                request_id=req_uuid,
                input_cost_usd=Decimal(0),
                output_cost_usd=Decimal(0),
                total_cost_usd=total_cost_usd,
                is_estimated=is_estimated,
            )
        )
        self._db.commit()

    def save_evaluation(self, result: EvaluationResult, evaluator_name: str = "deterministic") -> None:
        self._db.add(
            EvaluationRecord(
                evaluator_name=evaluator_name,
                quality_score=result.quality_score,
                passed=result.passed,
                details=result.checks,
            )
        )
        self._db.commit()
