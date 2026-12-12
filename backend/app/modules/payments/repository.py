import uuid
from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.sql.base import ExecutableOption

from app.modules.customers.models import Customer
from app.modules.payments.models import Payment, PaymentKind, PaymentMethod
from app.modules.sales.models import Sale
from app.shared import clock


class PaymentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _full() -> tuple[ExecutableOption, ...]:
        return (
            joinedload(Payment.customer),
            joinedload(Payment.sale),
            joinedload(Payment.method),
            joinedload(Payment.cashier),
        )

    def list_stmt(
        self,
        *,
        customer_id: uuid.UUID | None,
        sale_id: uuid.UUID | None,
        branch_id: uuid.UUID | None,
        method_id: uuid.UUID | None,
        cashier_id: uuid.UUID | None,
        kind: PaymentKind | None,
        date_from: date | None,
        date_to: date | None,
        search: str | None,
    ) -> Select[tuple[Payment]]:
        stmt = (
            select(Payment).options(*self._full()).order_by(Payment.paid_at.desc(), Payment.receipt_no.desc())
        )
        for column, value in (
            (Payment.customer_id, customer_id),
            (Payment.sale_id, sale_id),
            (Payment.branch_id, branch_id),
            (Payment.method_id, method_id),
            (Payment.cashier_id, cashier_id),
            (Payment.kind, kind),
        ):
            if value is not None:
                stmt = stmt.where(column == value)
        if date_from:
            stmt = stmt.where(Payment.paid_at >= clock.day_start(date_from))
        if date_to:
            stmt = stmt.where(Payment.paid_at < clock.day_start(date_to + timedelta(days=1)))
        if search:
            conditions: list[ColumnElement[bool]] = [
                Payment.customer_id.in_(
                    select(Customer.id).where(
                        Customer.full_name.icontains(search, autoescape=True)
                        | Customer.phone.icontains(search, autoescape=True)
                        | Customer.code.icontains(search, autoescape=True)
                    )
                )
            ]
            if search.isdecimal() and len(search) < 10:
                conditions.append(Payment.receipt_no == int(search))
                conditions.append(Payment.sale_id.in_(select(Sale.id).where(Sale.sale_no == int(search))))
            stmt = stmt.where(or_(*conditions))
        return stmt

    def get_full(self, payment_id: uuid.UUID) -> Payment | None:
        return self.db.scalar(
            select(Payment)
            .where(Payment.id == payment_id)
            .options(*self._full())
            .execution_options(populate_existing=True)
        )

    def lock(self, payment_id: uuid.UUID) -> Payment | None:
        return self.db.scalar(select(Payment).where(Payment.id == payment_id).with_for_update())

    def lock_sale(self, sale_id: uuid.UUID) -> Sale | None:
        return self.db.scalar(
            select(Sale).where(Sale.id == sale_id).with_for_update().execution_options(populate_existing=True)
        )

    def by_idempotency_key(self, key: str) -> Payment | None:
        return self.db.scalar(select(Payment).where(Payment.idempotency_key == key))

    def refunded(self, payment_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, Decimal]:
        if not payment_ids:
            return {}
        rows = self.db.execute(
            select(Payment.refund_of_id, func.sum(Payment.amount))
            .where(Payment.refund_of_id.in_(payment_ids))
            .group_by(Payment.refund_of_id)
        )
        return {pid: total for pid, total in rows if pid is not None}

    def methods(self, *, active_only: bool) -> Sequence[PaymentMethod]:
        stmt = select(PaymentMethod).order_by(PaymentMethod.created_at, PaymentMethod.code)
        if active_only:
            stmt = stmt.where(PaymentMethod.is_active)
        return self.db.scalars(stmt).all()
