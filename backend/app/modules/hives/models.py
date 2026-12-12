import uuid
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, IdMixin, TimestampMixin
from app.shared.columns import str_enum


class HiveType(StrEnum):
    DADANT = "DADANT"
    LANGSTROTH = "LANGSTROTH"
    RUTA = "RUTA"
    LAYENS = "LAYENS"
    NUCLEUS = "NUCLEUS"  # nukleus / otvodka
    OTHER = "OTHER"


class HiveStatus(StrEnum):
    ACTIVE = "ACTIVE"
    QUEENLESS = "QUEENLESS"  # onasiz
    SWARMED = "SWARMED"  # uchib ketgan
    SOLD = "SOLD"
    DEAD = "DEAD"  # nobud bo'lgan
    MERGED = "MERGED"  # boshqa oilaga qo'shilgan


# Statuses in which the colony still lives in the apiary and must be looked after.
LIVE_STATUSES = (HiveStatus.ACTIVE, HiveStatus.QUEENLESS)


class Temper(StrEnum):
    CALM = "CALM"
    NORMAL = "NORMAL"
    AGGRESSIVE = "AGGRESSIVE"


class Hive(IdMixin, TimestampMixin, Base):
    """One bee colony and the box it lives in."""

    __tablename__ = "hives"
    __table_args__ = (
        CheckConstraint("strength BETWEEN 1 AND 10", name="strength"),
        CheckConstraint("frames BETWEEN 0 AND 40", name="frames"),
        CheckConstraint("supers BETWEEN 0 AND 6", name="supers"),
        CheckConstraint("queen_year IS NULL OR queen_year BETWEEN 2000 AND 2100", name="queen_year"),
        Index("ix_hives_branch_status", "branch_id", "status"),
    )

    code: Mapped[str] = mapped_column(String(20), unique=True)  # painted on the box, e.g. "A-017"
    qr_token: Mapped[str] = mapped_column(String(50), unique=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"))
    hive_type: Mapped[HiveType] = mapped_column(str_enum(HiveType, "hive_type"), default=HiveType.DADANT)
    status: Mapped[HiveStatus] = mapped_column(str_enum(HiveStatus, "status"), default=HiveStatus.ACTIVE)
    breed: Mapped[str] = mapped_column(String(60), default="")  # Karpat, Karnika, mahalliy...
    queen_year: Mapped[int | None] = mapped_column(SmallInteger)
    queen_marked: Mapped[bool] = mapped_column(default=False)
    frames: Mapped[int] = mapped_column(SmallInteger, default=10)
    supers: Mapped[int] = mapped_column(SmallInteger, default=0)  # magazinlar / qo'shimcha korpus
    strength: Mapped[int] = mapped_column(SmallInteger, default=5)  # 1 (juda kuchsiz) .. 10 (juda kuchli)
    temper: Mapped[Temper] = mapped_column(str_enum(Temper, "temper"), default=Temper.NORMAL)
    origin: Mapped[str] = mapped_column(String(120), default="")  # sotib olingan, bo'lingan, tutilgan to'da
    installed_on: Mapped[date]
    # Denormalized by the inspections module in the same transaction as the inspection row.
    last_inspected_on: Mapped[date | None]
    closed_on: Mapped[date | None]  # sold / dead / swarmed / merged
    notes: Mapped[str] = mapped_column(String(2000), default="")
    archived_at: Mapped[datetime | None]
