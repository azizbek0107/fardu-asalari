import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, IdMixin, TimestampMixin
from app.modules.hives.models import Hive
from app.modules.products.models import Product
from app.modules.users.models import User
from app.shared.columns import QUANTITY


class Harvest(IdMixin, TimestampMixin, Base):
    """Honey (or wax, pollen...) taken from one hive or from a whole apiary at once."""

    __tablename__ = "harvests"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity"),
        CheckConstraint("moisture IS NULL OR moisture BETWEEN 10 AND 30", name="moisture"),
        CheckConstraint("frames IS NULL OR frames BETWEEN 1 AND 400", name="frames"),
        CheckConstraint("(voided_at IS NULL) = (void_reason IS NULL)", name="void"),
        Index("ix_harvests_branch_harvested_on", "branch_id", "harvested_on"),
        Index("ix_harvests_hive_id", "hive_id"),
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"))
    hive_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hives.id", ondelete="RESTRICT"))
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    harvested_on: Mapped[date]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)  # in the product's unit
    moisture: Mapped[Decimal | None] = mapped_column(QUANTITY)  # namlik, %; yetuk asal <= 18-20%
    frames: Mapped[int | None] = mapped_column(SmallInteger)  # olingan ramkalar soni
    note: Mapped[str] = mapped_column(String(500), default="")
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    voided_at: Mapped[datetime | None]
    void_reason: Mapped[str | None] = mapped_column(String(500))

    hive: Mapped[Hive | None] = relationship(lazy="raise")
    product: Mapped[Product] = relationship(lazy="raise")
    author: Mapped[User | None] = relationship(lazy="raise")
