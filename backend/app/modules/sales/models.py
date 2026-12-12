import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, Sequence, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, IdMixin, TimestampMixin
from app.modules.customers.models import Customer
from app.modules.products.models import Product
from app.modules.users.models import User
from app.shared.columns import MONEY, QUANTITY, str_enum


class SaleStatus(StrEnum):
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


sale_no_seq = Sequence("sale_no_seq", start=1, metadata=Base.metadata)


class Sale(IdMixin, TimestampMixin, Base):
    __tablename__ = "sales"
    __table_args__ = (
        CheckConstraint("subtotal >= 0", name="subtotal"),
        CheckConstraint("discount >= 0 AND discount <= subtotal", name="discount"),
        CheckConstraint("total = subtotal - discount", name="total"),
        CheckConstraint("paid_amount >= 0 AND paid_amount <= total", name="paid_amount"),
        Index("ix_sales_branch_sold_on", "branch_id", "sold_on"),
        Index(
            "ix_sales_debt",
            "customer_id",
            postgresql_where=text("paid_amount < total AND status <> 'CANCELLED'"),
        ),
    )

    sale_no: Mapped[int] = mapped_column(sale_no_seq, server_default=sale_no_seq.next_value(), unique=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"))
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    sold_on: Mapped[date]
    subtotal: Mapped[Decimal] = mapped_column(MONEY)
    discount: Mapped[Decimal] = mapped_column(MONEY, default=Decimal(0))
    total: Mapped[Decimal] = mapped_column(MONEY)
    # Maintained by the payments ledger in the same transaction as the payment row.
    paid_amount: Mapped[Decimal] = mapped_column(MONEY, default=Decimal(0))
    status: Mapped[SaleStatus] = mapped_column(str_enum(SaleStatus, "status"), default=SaleStatus.COMPLETED)
    note: Mapped[str] = mapped_column(String(500), default="")
    cancelled_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(String(500))
    sold_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True)
    request_hash: Mapped[str | None] = mapped_column(String(64))

    customer: Mapped[Customer | None] = relationship(lazy="raise")
    seller: Mapped[User | None] = relationship(lazy="raise")
    items: Mapped[list["SaleItem"]] = relationship(
        lazy="raise", order_by="SaleItem.position", back_populates="sale", cascade="all, delete-orphan"
    )

    @property
    def balance(self) -> Decimal:
        if self.status == SaleStatus.CANCELLED:
            return Decimal("0.00")
        return self.total - self.paid_amount


class SaleItem(IdMixin, Base):
    __tablename__ = "sale_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity"),
        CheckConstraint("unit_price >= 0", name="unit_price"),
        CheckConstraint("line_total >= 0", name="line_total"),
    )

    sale_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sales.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    unit_price: Mapped[Decimal] = mapped_column(MONEY)  # price at the moment of sale
    line_total: Mapped[Decimal] = mapped_column(MONEY)

    sale: Mapped[Sale] = relationship(lazy="raise", back_populates="items")
    product: Mapped[Product] = relationship(lazy="raise")
