import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, Sequence, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, CreatedAtMixin, IdMixin, TimestampMixin
from app.modules.customers.models import Customer
from app.modules.sales.models import Sale
from app.modules.users.models import User
from app.shared.columns import MONEY, str_enum


class MethodKind(StrEnum):
    CASH = "CASH"
    CARD = "CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    ONLINE = "ONLINE"
    OTHER = "OTHER"


class PaymentKind(StrEnum):
    PAYMENT = "PAYMENT"
    REFUND = "REFUND"


class PaymentPurpose(StrEnum):
    SALE = "SALE"  # sotuv bo'yicha to'lov yoki nasiya qaytarilishi
    SERVICE = "SERVICE"  # changlatish xizmati, ari oilasini ijaraga berish va h.k.
    OTHER = "OTHER"


class PaymentMethod(IdMixin, TimestampMixin, Base):
    __tablename__ = "payment_methods"

    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(60))
    kind: Mapped[MethodKind] = mapped_column(str_enum(MethodKind, "kind"))
    is_active: Mapped[bool] = mapped_column(default=True)


receipt_no_seq = Sequence("receipt_no_seq", start=1, metadata=Base.metadata)


class Payment(IdMixin, CreatedAtMixin, Base):
    """Append-only ledger. A database trigger rejects UPDATE and DELETE."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("(kind = 'REFUND') = (refund_of_id IS NOT NULL)", name="refund_link"),
        CheckConstraint("(purpose = 'SALE') = (sale_id IS NOT NULL)", name="purpose_link"),
        Index("ix_payments_branch_paid_at", "branch_id", "paid_at"),
        Index("ix_payments_paid_at", "paid_at"),
    )

    receipt_no: Mapped[int] = mapped_column(
        receipt_no_seq, server_default=receipt_no_seq.next_value(), unique=True
    )
    kind: Mapped[PaymentKind] = mapped_column(str_enum(PaymentKind, "kind"))
    purpose: Mapped[PaymentPurpose] = mapped_column(str_enum(PaymentPurpose, "purpose"))
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    sale_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sales.id", ondelete="RESTRICT"), index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"))
    method_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("payment_methods.id", ondelete="RESTRICT"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(MONEY)  # always positive; `kind` carries the sign
    refund_of_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("payments.id", ondelete="RESTRICT"), index=True
    )
    note: Mapped[str] = mapped_column(String(500), default="")
    cashier_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    paid_at: Mapped[datetime]
    idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True)
    request_hash: Mapped[str | None] = mapped_column(String(64))

    customer: Mapped[Customer | None] = relationship(lazy="raise")
    sale: Mapped[Sale | None] = relationship(lazy="raise")
    method: Mapped[PaymentMethod] = relationship(lazy="raise")
    cashier: Mapped[User | None] = relationship(lazy="raise")
