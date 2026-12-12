"""Low-level money writes shared by payments and sales."""

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import RuleViolationError
from app.modules.audit import service as audit
from app.modules.payments.models import Payment, PaymentKind, PaymentMethod, PaymentPurpose
from app.modules.sales.models import Sale, SaleStatus
from app.shared import clock


class Ledger:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def active_method(self, method_id: uuid.UUID) -> PaymentMethod:
        method = self.db.get(PaymentMethod, method_id)
        if method is None or not method.is_active:
            raise RuleViolationError("To'lov usuli topilmadi yoki faol emas", code="payment_method_invalid")
        return method

    def pay_sale(
        self,
        sale: Sale,
        method_id: uuid.UUID,
        amount: Decimal,
        branch_id: uuid.UUID,
        *,
        note: str = "",
        key: str | None = None,
        request_hash: str | None = None,
    ) -> Payment:
        """`sale` must be locked by the caller (or created in this transaction)."""
        if sale.status == SaleStatus.CANCELLED:
            raise RuleViolationError("Bekor qilingan sotuvga to'lov qabul qilinmaydi", code="cancelled")
        if amount > sale.balance:
            raise RuleViolationError(
                "To'lov qarz summasidan katta", code="overpayment", details={"balance": str(sale.balance)}
            )
        sale.paid_amount += amount
        return self.write(
            kind=PaymentKind.PAYMENT,
            purpose=PaymentPurpose.SALE,
            customer_id=sale.customer_id,
            sale_id=sale.id,
            branch_id=branch_id,
            method_id=method_id,
            amount=amount,
            note=note,
            key=key,
            request_hash=request_hash,
        )

    def write(
        self,
        *,
        kind: PaymentKind,
        purpose: PaymentPurpose,
        customer_id: uuid.UUID | None,
        sale_id: uuid.UUID | None,
        branch_id: uuid.UUID,
        method_id: uuid.UUID,
        amount: Decimal,
        note: str,
        key: str | None,
        request_hash: str | None,
        refund_of_id: uuid.UUID | None = None,
    ) -> Payment:
        self.active_method(method_id)
        payment = Payment(
            kind=kind,
            purpose=purpose,
            customer_id=customer_id,
            sale_id=sale_id,
            branch_id=branch_id,
            method_id=method_id,
            amount=amount,
            refund_of_id=refund_of_id,
            note=note,
            cashier_id=self.actor.user_id,
            paid_at=clock.utcnow(),
            idempotency_key=key,
            request_hash=request_hash,
        )
        self.db.add(payment)
        self.db.flush()
        audit.record(
            self.db,
            self.actor,
            "payment.refunded" if kind == PaymentKind.REFUND else "payment.created",
            "payment",
            payment.id,
            {"amount": amount, "customer_id": customer_id, "sale_id": sale_id, "note": note},
        )
        return payment
