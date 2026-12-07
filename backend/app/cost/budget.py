from decimal import Decimal

from app.cost.models import CostRecord


class BudgetExceededError(Exception):
    """Raised when a user's spending would exceed their configured monthly budget."""


class BudgetTracker:
    """Tracks per-user monthly spending and enforces budget limits."""

    def __init__(self) -> None:
        self._monthly_spend: dict[str, Decimal] = {}
        self._monthly_limits: dict[str, Decimal] = {}

    def set_monthly_limit(self, user_id: str, limit_usd: Decimal) -> None:
        self._monthly_limits[user_id] = limit_usd

    def get_monthly_spend(self, user_id: str) -> Decimal:
        return self._monthly_spend.get(user_id, Decimal(0))

    def check_budget(self, user_id: str, estimated_cost_usd: Decimal = Decimal(0)) -> None:
        limit = self._monthly_limits.get(user_id)
        if limit is None:
            return
        projected = self.get_monthly_spend(user_id) + estimated_cost_usd
        if projected > limit:
            raise BudgetExceededError(
                f"User '{user_id}' projected spend (${projected}) exceeds monthly limit (${limit})"
            )

    def record_cost(self, record: CostRecord) -> Decimal:
        current = self.get_monthly_spend(record.user_id)
        updated = current + record.total_cost_usd
        self._monthly_spend[record.user_id] = updated
        return updated
