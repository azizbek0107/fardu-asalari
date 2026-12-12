import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import ConflictError, NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.branches.models import Branch
from app.modules.customers.repository import CustomerRepository
from app.modules.payments.ledger import Ledger
from app.modules.payments.models import Payment, PaymentKind, PaymentMethod
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.schemas import (
    PaymentCreate,
    PaymentMethodCreate,
    PaymentMethodUpdate,
    PaymentOut,
    ReceiptOut,
    RefundCreate,
)
from app.modules.sales.service import SaleService
from app.modules.settings.service import load_settings
from app.shared import idempotency
from app.shared.pagination import PageParams, paginate


class PaymentService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.repo = PaymentRepository(db)

    # --- queries ---------------------------------------------------------------
    def page(self, paging: PageParams, *, branch_id: uuid.UUID | None, **filters: Any) -> dict[str, Any]:
        stmt = self.repo.list_stmt(branch_id=self.actor.scope_branch(branch_id), **filters)
        result = paginate(self.db, stmt, paging)
        refunded = self.repo.refunded([p.id for p in result["items"]])
        result["items"] = [PaymentOut.build(p, refunded.get(p.id, Decimal(0))) for p in result["items"]]
        return result

    def get(self, payment_id: uuid.UUID) -> PaymentOut:
        payment = self.repo.get_full(payment_id)
        if payment is None:
            raise NotFoundError("To'lov topilmadi")
        self.actor.ensure_branch(payment.branch_id)
        return PaymentOut.build(payment, self.repo.refunded([payment.id]).get(payment.id, Decimal(0)))

    def receipt(self, payment_id: uuid.UUID) -> ReceiptOut:
        payment = self.get(payment_id)
        settings = load_settings(self.db)
        return ReceiptOut(
            farm_name=settings.farm_name,
            farm_phone=settings.phone,
            farm_address=settings.address,
            currency=settings.currency,
            footer=settings.receipt_footer,
            branch_name=self.db.get_one(Branch, payment.branch_id).name,
            sale=SaleService(self.db, self.actor).get(payment.sale_id) if payment.sale_id else None,
            payment=payment,
        )

    # --- commands --------------------------------------------------------------
    def create(self, data: PaymentCreate, key: str) -> PaymentOut:
        request_hash = idempotency.fingerprint("payment.create", self.actor, data)
        if existing := self._replay(key, request_hash):
            return existing
        customer_id = data.customer_id
        if customer_id is not None and CustomerRepository(self.db).get(customer_id) is None:
            raise NotFoundError("Mijoz topilmadi")
        ledger = Ledger(self.db, self.actor)
        if data.sale_id is not None:
            sale = self.repo.lock_sale(data.sale_id)
            if sale is None or (customer_id is not None and sale.customer_id != customer_id):
                raise NotFoundError("Bunday sotuv topilmadi")
            self.actor.ensure_branch(sale.branch_id)
            branch_id = self.actor.working_branch(self.db, data.branch_id or sale.branch_id)
            payment = ledger.pay_sale(
                sale,
                data.method_id,
                data.amount,
                branch_id,
                note=data.note,
                key=key,
                request_hash=request_hash,
            )
        else:
            payment = ledger.write(
                kind=PaymentKind.PAYMENT,
                purpose=data.purpose,
                customer_id=customer_id,
                sale_id=None,
                branch_id=self.actor.working_branch(self.db, data.branch_id),
                method_id=data.method_id,
                amount=data.amount,
                note=data.note,
                key=key,
                request_hash=request_hash,
            )
        return self.get(payment.id)

    def refund(self, payment_id: uuid.UUID, data: RefundCreate, key: str) -> PaymentOut:
        """Adds a REFUND row; the original payment is never changed."""
        request_hash = idempotency.fingerprint("payment.refund", self.actor, data, payment=payment_id)
        if existing := self._replay(key, request_hash):
            return existing
        original = self.db.get(Payment, payment_id)
        if original is None:
            raise NotFoundError("To'lov topilmadi")
        self.actor.ensure_branch(original.branch_id)
        if original.kind == PaymentKind.REFUND:
            raise RuleViolationError("Qaytarilgan to'lovni qayta qaytarib bo'lmaydi", code="refund_of_refund")
        # Same lock order as payments: sale first.
        sale = self.repo.lock_sale(original.sale_id) if original.sale_id else None
        self.repo.lock(payment_id)
        left = original.amount - self.repo.refunded([payment_id]).get(payment_id, Decimal(0))
        if data.amount > left:
            raise RuleViolationError(
                "Qaytarish summasi to'lov qoldig'idan katta",
                code="refund_too_big",
                details={"left": str(left)},
            )
        if sale is not None:
            sale.paid_amount -= data.amount
        refund = Ledger(self.db, self.actor).write(
            kind=PaymentKind.REFUND,
            purpose=original.purpose,
            customer_id=original.customer_id,
            sale_id=original.sale_id,
            branch_id=original.branch_id,
            method_id=data.method_id or original.method_id,
            amount=data.amount,
            note=data.reason,
            key=key,
            request_hash=request_hash,
            refund_of_id=original.id,
        )
        return self.get(refund.id)

    # --- payment methods -------------------------------------------------------
    def methods(self, *, active_only: bool) -> Sequence[PaymentMethod]:
        return self.repo.methods(active_only=active_only)

    def create_method(self, data: PaymentMethodCreate) -> PaymentMethod:
        if self.db.scalar(select(PaymentMethod.id).where(PaymentMethod.code == data.code)):
            raise ConflictError("Bu kodli to'lov usuli mavjud", code="method_exists")
        method = PaymentMethod(**data.model_dump())
        self.db.add(method)
        self.db.flush()
        audit.record(
            self.db, self.actor, "payment_method.created", "payment_method", method.id, data.model_dump()
        )
        return method

    def update_method(self, method_id: uuid.UUID, data: PaymentMethodUpdate) -> PaymentMethod:
        method = self.db.get(PaymentMethod, method_id)
        if method is None:
            raise NotFoundError("To'lov usuli topilmadi")
        for key, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
            setattr(method, key, value)
        audit.record(
            self.db, self.actor, "payment_method.updated", "payment_method", method.id, audit.diff(method)
        )
        self.db.flush()
        return method

    def _replay(self, key: str, request_hash: str) -> PaymentOut | None:
        idempotency.claim(self.db, key)
        existing = self.repo.by_idempotency_key(key)
        if existing is None:
            return None
        idempotency.ensure_same_request(existing.request_hash, request_hash)
        return self.get(existing.id)
