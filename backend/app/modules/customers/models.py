from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Index, Sequence, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, IdMixin, TimestampMixin
from app.shared.columns import str_enum


class CustomerKind(StrEnum):
    RETAIL = "RETAIL"  # chakana xaridor
    WHOLESALE = "WHOLESALE"  # ulgurji xaridor
    SHOP = "SHOP"  # do'kon / supermarket
    RESELLER = "RESELLER"  # vositachi


class CustomerStatus(StrEnum):
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"  # credit no longer given


customer_no_seq = Sequence("customer_no_seq", start=1001, metadata=Base.metadata)


class Customer(IdMixin, TimestampMixin, Base):
    __tablename__ = "customers"
    # Trigram search index is created in the migration.
    __table_args__ = (
        # A phone number belongs to one living record; deleted customers free it up.
        Index("uq_customers_phone_live", "phone", unique=True, postgresql_where=text("deleted_at IS NULL")),
        Index("ix_customers_created_at", "created_at"),
    )

    code: Mapped[str] = mapped_column(String(20), unique=True)  # "MJ-1001"
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(20))
    kind: Mapped[CustomerKind] = mapped_column(str_enum(CustomerKind, "kind"), default=CustomerKind.RETAIL)
    company: Mapped[str] = mapped_column(String(120), default="")
    address: Mapped[str] = mapped_column(String(200), default="")
    notes: Mapped[str] = mapped_column(String(2000), default="")
    status: Mapped[CustomerStatus] = mapped_column(
        str_enum(CustomerStatus, "status"), default=CustomerStatus.ACTIVE
    )
    registered_on: Mapped[date]
    deleted_at: Mapped[datetime | None]
