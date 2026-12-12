import uuid
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, CreatedAtMixin, IdMixin, TimestampMixin
from app.modules.users.models import User
from app.shared.columns import MONEY, QUANTITY, str_enum


class ProductCategory(StrEnum):
    HONEY = "HONEY"  # asal
    COMB_HONEY = "COMB_HONEY"  # mumli (sotali) asal
    WAX = "WAX"  # mum
    PROPOLIS = "PROPOLIS"
    POLLEN = "POLLEN"  # gulchang
    BEE_BREAD = "BEE_BREAD"  # perga
    ROYAL_JELLY = "ROYAL_JELLY"  # ona sut
    BEE_PACKAGE = "BEE_PACKAGE"  # ari paketi
    QUEEN = "QUEEN"  # ona ari
    OTHER = "OTHER"


class Unit(StrEnum):
    KG = "KG"
    G = "G"
    L = "L"
    PIECE = "PIECE"


class MovementType(StrEnum):
    HARVEST = "HARVEST"
    HARVEST_VOID = "HARVEST_VOID"
    SALE = "SALE"
    SALE_CANCEL = "SALE_CANCEL"
    ADJUSTMENT = "ADJUSTMENT"  # inventarizatsiya
    WRITE_OFF = "WRITE_OFF"  # buzilgan, kristallangan, o'z ehtiyoj


class Product(IdMixin, TimestampMixin, Base):
    """What the farm sells. Stock is kept for the whole farm, in `unit`."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price"),
        CheckConstraint("wholesale_price IS NULL OR wholesale_price >= 0", name="wholesale_price"),
        CheckConstraint("stock >= 0", name="stock"),
        CheckConstraint("min_stock >= 0", name="min_stock"),
    )

    name: Mapped[str] = mapped_column(String(100), unique=True)  # "Paxta asali", "Tog' asali"...
    category: Mapped[ProductCategory] = mapped_column(
        str_enum(ProductCategory, "category"), default=ProductCategory.HONEY
    )
    unit: Mapped[Unit] = mapped_column(str_enum(Unit, "unit"), default=Unit.KG)
    price: Mapped[Decimal] = mapped_column(MONEY)  # retail, per unit
    wholesale_price: Mapped[Decimal | None] = mapped_column(MONEY)
    # Changed only together with a ProductMovement row.
    stock: Mapped[Decimal] = mapped_column(QUANTITY, default=Decimal(0))
    min_stock: Mapped[Decimal] = mapped_column(QUANTITY, default=Decimal(0))
    description: Mapped[str] = mapped_column(String(500), default="")
    is_public: Mapped[bool] = mapped_column(default=True)  # shown on the website
    is_active: Mapped[bool] = mapped_column(default=True)


class ProductMovement(IdMixin, CreatedAtMixin, Base):
    """Append-only stock ledger. A database trigger rejects UPDATE and DELETE."""

    __tablename__ = "product_movements"
    __table_args__ = (
        CheckConstraint("delta <> 0", name="delta"),
        CheckConstraint("stock_after >= 0", name="stock_after"),
        Index("ix_product_movements_product_created_at", "product_id", "created_at"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    type: Mapped[MovementType] = mapped_column(str_enum(MovementType, "type"))
    delta: Mapped[Decimal] = mapped_column(QUANTITY)  # signed
    stock_after: Mapped[Decimal] = mapped_column(QUANTITY)
    harvest_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("harvests.id", ondelete="RESTRICT"), index=True
    )
    sale_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sales.id", ondelete="RESTRICT"), index=True)
    note: Mapped[str] = mapped_column(String(500), default="")
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))

    author: Mapped[User | None] = relationship(lazy="raise")
