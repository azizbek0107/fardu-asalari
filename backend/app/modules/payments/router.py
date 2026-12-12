import uuid
from collections.abc import Sequence
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.actor import Actor
from app.api.dependencies import DB, CurrentActor, IdempotencyKey, require
from app.core.permissions import P
from app.modules.payments.models import PaymentKind, PaymentMethod
from app.modules.payments.schemas import (
    PaymentCreate,
    PaymentMethodCreate,
    PaymentMethodOut,
    PaymentMethodUpdate,
    PaymentOut,
    ReceiptOut,
    RefundCreate,
)
from app.modules.payments.service import PaymentService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(tags=["To'lovlar"])
Reader = Annotated[Actor, Depends(require(P.PAYMENTS_READ))]
Cashier = Annotated[Actor, Depends(require(P.PAYMENTS_CREATE))]
Refunder = Annotated[Actor, Depends(require(P.PAYMENTS_REFUND))]
SettingsManager = Annotated[Actor, Depends(require(P.SETTINGS_MANAGE))]


@router.get("/payments", response_model=Page[PaymentOut])
def list_payments(
    db: DB,
    actor: Reader,
    paging: Paging,
    customer_id: uuid.UUID | None = None,
    sale_id: uuid.UUID | None = None,
    branch_id: uuid.UUID | None = None,
    method_id: uuid.UUID | None = None,
    cashier_id: uuid.UUID | None = None,
    kind: PaymentKind | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> dict[str, Any]:
    return PaymentService(db, actor).page(
        paging,
        customer_id=customer_id,
        sale_id=sale_id,
        branch_id=branch_id,
        method_id=method_id,
        cashier_id=cashier_id,
        kind=kind,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )


@router.post("/payments", response_model=PaymentOut, status_code=201)
def create_payment(body: PaymentCreate, db: DB, actor: Cashier, key: IdempotencyKey) -> PaymentOut:
    return PaymentService(db, actor).create(body, key)


@router.get("/payments/{payment_id}", response_model=PaymentOut)
def get_payment(payment_id: uuid.UUID, db: DB, actor: Reader) -> PaymentOut:
    return PaymentService(db, actor).get(payment_id)


@router.get("/payments/{payment_id}/receipt", response_model=ReceiptOut)
def get_receipt(payment_id: uuid.UUID, db: DB, actor: Reader) -> ReceiptOut:
    return PaymentService(db, actor).receipt(payment_id)


@router.post("/payments/{payment_id}/refund", response_model=PaymentOut, status_code=201)
def refund_payment(
    payment_id: uuid.UUID, body: RefundCreate, db: DB, actor: Refunder, key: IdempotencyKey
) -> PaymentOut:
    return PaymentService(db, actor).refund(payment_id, body, key)


@router.get("/payment-methods", response_model=list[PaymentMethodOut])
def list_methods(db: DB, actor: CurrentActor, active_only: bool = False) -> Sequence[PaymentMethod]:
    return PaymentService(db, actor).methods(active_only=active_only)


@router.post("/payment-methods", response_model=PaymentMethodOut, status_code=201)
def create_method(body: PaymentMethodCreate, db: DB, actor: SettingsManager) -> PaymentMethod:
    return PaymentService(db, actor).create_method(body)


@router.patch("/payment-methods/{method_id}", response_model=PaymentMethodOut)
def update_method(
    method_id: uuid.UUID, body: PaymentMethodUpdate, db: DB, actor: SettingsManager
) -> PaymentMethod:
    return PaymentService(db, actor).update_method(method_id, body)
