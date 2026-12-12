import uuid
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, CreatedAtMixin, IdMixin, TimestampMixin
from app.modules.users.models import User
from app.shared.columns import MONEY, QUANTITY, str_enum


class MovementType(StrEnum):
    PURCHASE = "PURCHASE"
    SALE = "SALE"
    WRITE_OFF = "WRITE_OFF"
    ADJUSTMENT = "ADJUSTMENT"


class InventoryItem(IdMixin, TimestampMixin, Base):
    __tablename__ = "inventory_items"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="quantity"),
        CheckConstraint("min_quantity >= 0", name="min_quantity"),
        CheckConstraint("sale_price >= 0", name="sale_price"),
    )

    name: Mapped[str] = mapped_column(String(120))
    sku: Mapped[str | None] = mapped_column(String(40), unique=True)
    unit: Mapped[str] = mapped_column(String(20), default="dona")
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"), index=True)
    # Changed only together with an InventoryTransaction.
    quantity: Mapped[Decimal] = mapped_column(QUANTITY, default=Decimal(0))
    min_quantity: Mapped[Decimal] = mapped_column(QUANTITY, default=Decimal(0))
    sale_price: Mapped[Decimal] = mapped_column(MONEY, default=Decimal(0))
    is_active: Mapped[bool] = mapped_column(default=True)


class InventoryTransaction(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "inventory_transactions"
    __table_args__ = (
        CheckConstraint("delta <> 0", name="delta"),
        Index("ix_inventory_transactions_item_created_at", "item_id", "created_at"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"))
    type: Mapped[MovementType] = mapped_column(str_enum(MovementType, "type"))
    delta: Mapped[Decimal] = mapped_column(QUANTITY)  # signed
    quantity_after: Mapped[Decimal] = mapped_column(QUANTITY)
    unit_price: Mapped[Decimal | None] = mapped_column(MONEY)
    note: Mapped[str] = mapped_column(String(500), default="")
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))

    author: Mapped[User | None] = relationship(lazy="raise")
