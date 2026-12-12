import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, IdMixin, TimestampMixin
from app.modules.payments.models import PaymentMethod
from app.shared.columns import MONEY, str_enum


class ExpenseCategory(StrEnum):
    FEED = "FEED"  # shakar, kandi, oziqa
    MEDICINE = "MEDICINE"
    EQUIPMENT = "EQUIPMENT"  # uya, ramka, asal ajratgich
    PACKAGING = "PACKAGING"  # banka, qopqoq, yorliq
    TRANSPORT = "TRANSPORT"  # ko'chma pasekachilik
    SALARY = "SALARY"
    RENT = "RENT"
    UTILITIES = "UTILITIES"
    QUEENS = "QUEENS"  # ona ari, ari paketi xaridi
    MARKETING = "MARKETING"
    TAX = "TAX"
    OTHER = "OTHER"


class Expense(IdMixin, TimestampMixin, Base):
    """Expenses are voided, never deleted."""

    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("(voided_at IS NULL) = (void_reason IS NULL)", name="void"),
        Index("ix_expenses_branch_spent_on", "branch_id", "spent_on"),
    )

    category: Mapped[ExpenseCategory] = mapped_column(str_enum(ExpenseCategory, "category"))
    amount: Mapped[Decimal] = mapped_column(MONEY)
    spent_on: Mapped[date]
    description: Mapped[str] = mapped_column(String(500), default="")
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"))
    method_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payment_methods.id", ondelete="RESTRICT"))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    voided_at: Mapped[datetime | None]
    voided_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    void_reason: Mapped[str | None] = mapped_column(String(500))

    method: Mapped[PaymentMethod] = relationship(lazy="raise")
