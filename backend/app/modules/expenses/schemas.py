import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import StringConstraints, field_validator

from app.modules.expenses.models import ExpenseCategory
from app.shared import clock
from app.shared.types import ApiModel, InputModel, PositiveMoney, Reason


class ExpenseOut(ApiModel):
    id: uuid.UUID
    category: ExpenseCategory
    amount: Decimal
    spent_on: date
    description: str
    branch_id: uuid.UUID
    method_id: uuid.UUID
    method_name: str
    voided_at: datetime | None
    void_reason: str | None
    created_at: datetime


class ExpenseCreate(InputModel):
    category: ExpenseCategory
    amount: PositiveMoney
    spent_on: date
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    branch_id: uuid.UUID | None = None
    method_id: uuid.UUID

    @field_validator("spent_on")
    @classmethod
    def _not_future(cls, value: date) -> date:
        if not date(2000, 1, 1) <= value <= clock.today():
            raise ValueError("Xarajat sanasi noto'g'ri")
        return value


class ExpenseVoid(InputModel):
    reason: Reason
