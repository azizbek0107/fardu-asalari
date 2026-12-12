import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import StringConstraints, model_validator

from app.modules.payments.models import MethodKind, Payment, PaymentKind, PaymentPurpose
from app.modules.sales.schemas import SaleOut
from app.shared.types import ApiModel, InputModel, PositiveMoney, Reason

Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class PaymentMethodOut(ApiModel):
    id: uuid.UUID
    code: str
    name: str
    kind: MethodKind
    is_active: bool


class PaymentMethodCreate(InputModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Z][A-Z0-9_]{1,29}$")]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
    kind: MethodKind


class PaymentMethodUpdate(InputModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)] | None = None
    is_active: bool | None = None


class PaymentCreate(InputModel):
    """A debt payment for a sale, or a stand-alone income (service, other)."""

    customer_id: uuid.UUID | None = None
    sale_id: uuid.UUID | None = None
    purpose: PaymentPurpose = PaymentPurpose.SALE
    branch_id: uuid.UUID | None = None
    method_id: uuid.UUID
    amount: PositiveMoney
    note: Note = ""

    @model_validator(mode="after")
    def _purpose(self) -> Self:
        if (self.purpose == PaymentPurpose.SALE) != (self.sale_id is not None):
            raise ValueError("Sotuv to'lovi uchun sotuv ko'rsatilishi shart")
        return self


class RefundCreate(InputModel):
    amount: PositiveMoney
    reason: Reason
    method_id: uuid.UUID | None = None


class PaymentOut(ApiModel):
    id: uuid.UUID
    receipt_no: int
    kind: PaymentKind
    purpose: PaymentPurpose
    customer_id: uuid.UUID | None
    customer_name: str | None
    customer_code: str | None
    sale_id: uuid.UUID | None
    sale_no: int | None
    branch_id: uuid.UUID
    method_id: uuid.UUID
    method_name: str
    amount: Decimal
    refunded_amount: Decimal
    refund_of_id: uuid.UUID | None
    note: str
    cashier_name: str | None
    paid_at: datetime

    @classmethod
    def build(cls, p: Payment, refunded: Decimal = Decimal(0)) -> "PaymentOut":
        return cls(
            id=p.id,
            receipt_no=p.receipt_no,
            kind=p.kind,
            purpose=p.purpose,
            customer_id=p.customer_id,
            customer_name=p.customer.full_name if p.customer else None,
            customer_code=p.customer.code if p.customer else None,
            sale_id=p.sale_id,
            sale_no=p.sale.sale_no if p.sale else None,
            branch_id=p.branch_id,
            method_id=p.method_id,
            method_name=p.method.name,
            amount=p.amount,
            refunded_amount=refunded,
            refund_of_id=p.refund_of_id,
            note=p.note,
            cashier_name=p.cashier.full_name if p.cashier else None,
            paid_at=p.paid_at,
        )


class ReceiptOut(ApiModel):
    farm_name: str
    farm_phone: str | None
    farm_address: str
    currency: str
    footer: str
    branch_name: str
    sale: SaleOut | None
    payment: PaymentOut
