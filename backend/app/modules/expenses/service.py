import uuid
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.actor import Actor
from app.core.exceptions import ConflictError, NotFoundError
from app.modules.audit import service as audit
from app.modules.expenses.models import Expense, ExpenseCategory
from app.modules.expenses.schemas import ExpenseCreate, ExpenseOut
from app.modules.payments.ledger import Ledger
from app.shared import clock
from app.shared.pagination import PageParams, paginate


class ExpenseService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def page(
        self,
        paging: PageParams,
        *,
        branch_id: uuid.UUID | None,
        category: ExpenseCategory | None,
        date_from: date | None,
        date_to: date | None,
        include_voided: bool,
    ) -> dict[str, Any]:
        branch_id = self.actor.scope_branch(branch_id)
        stmt = (
            select(Expense)
            .options(joinedload(Expense.method))
            .order_by(Expense.spent_on.desc(), Expense.created_at.desc())
        )
        if branch_id is not None:
            stmt = stmt.where(Expense.branch_id == branch_id)
        if category is not None:
            stmt = stmt.where(Expense.category == category)
        if date_from is not None:
            stmt = stmt.where(Expense.spent_on >= date_from)
        if date_to is not None:
            stmt = stmt.where(Expense.spent_on <= date_to)
        if not include_voided:
            stmt = stmt.where(Expense.voided_at.is_(None))
        result = paginate(self.db, stmt, paging)
        result["items"] = [self._out(e) for e in result["items"]]
        return result

    def create(self, data: ExpenseCreate) -> ExpenseOut:
        method = Ledger(self.db, self.actor).active_method(data.method_id)
        expense = Expense(
            **data.model_dump(exclude={"branch_id"}),
            branch_id=self.actor.working_branch(self.db, data.branch_id),
            created_by=self.actor.user_id,
        )
        expense.method = method
        self.db.add(expense)
        self.db.flush()
        audit.record(
            self.db, self.actor, "expense.created", "expense", expense.id,
            {"category": expense.category, "amount": expense.amount, "spent_on": expense.spent_on},
        )  # fmt: skip
        return self._out(expense)

    def void(self, expense_id: uuid.UUID, reason: str) -> ExpenseOut:
        expense = self.db.scalar(
            select(Expense)
            .where(Expense.id == expense_id)
            .options(joinedload(Expense.method))
            .with_for_update(of=Expense)
        )
        if expense is None:
            raise NotFoundError("Xarajat topilmadi")
        self.actor.ensure_branch(expense.branch_id)
        if expense.voided_at is not None:
            raise ConflictError("Xarajat allaqachon bekor qilingan", code="already_voided")
        expense.voided_at = clock.utcnow()
        expense.voided_by = self.actor.user_id
        expense.void_reason = reason
        audit.record(self.db, self.actor, "expense.voided", "expense", expense.id, {"reason": reason})
        self.db.flush()
        return self._out(expense)

    @staticmethod
    def _out(e: Expense) -> ExpenseOut:
        return ExpenseOut(
            **{f: getattr(e, f) for f in ExpenseOut.model_fields if f != "method_name"},
            method_name=e.method.name,
        )
