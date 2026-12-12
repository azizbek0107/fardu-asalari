import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.expenses.models import ExpenseCategory
from app.modules.expenses.schemas import ExpenseCreate, ExpenseOut, ExpenseVoid
from app.modules.expenses.service import ExpenseService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/expenses", tags=["Xarajatlar"])
Reader = Annotated[Actor, Depends(require(P.EXPENSES_READ))]
Manager = Annotated[Actor, Depends(require(P.EXPENSES_MANAGE))]


@router.get("", response_model=Page[ExpenseOut])
def list_expenses(
    db: DB,
    actor: Reader,
    paging: Paging,
    branch_id: uuid.UUID | None = None,
    category: ExpenseCategory | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    include_voided: bool = False,
) -> dict[str, Any]:
    return ExpenseService(db, actor).page(
        paging,
        branch_id=branch_id,
        category=category,
        date_from=date_from,
        date_to=date_to,
        include_voided=include_voided,
    )


@router.post("", response_model=ExpenseOut, status_code=201)
def create_expense(body: ExpenseCreate, db: DB, actor: Manager) -> ExpenseOut:
    return ExpenseService(db, actor).create(body)


@router.post("/{expense_id}/void", response_model=ExpenseOut)
def void_expense(expense_id: uuid.UUID, body: ExpenseVoid, db: DB, actor: Manager) -> ExpenseOut:
    return ExpenseService(db, actor).void(expense_id, body.reason)
