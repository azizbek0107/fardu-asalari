import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, IdMixin, TimestampMixin
from app.modules.hives.models import Hive, Temper
from app.modules.users.models import User
from app.shared.columns import QUANTITY, str_enum


class Disease(StrEnum):
    NONE = "NONE"
    VARROA = "VARROA"  # varroatoz
    NOSEMA = "NOSEMA"  # nozematoz
    AMERICAN_FOULBROOD = "AMERICAN_FOULBROOD"  # amerika chirishi
    EUROPEAN_FOULBROOD = "EUROPEAN_FOULBROOD"  # yevropa chirishi
    CHALKBROOD = "CHALKBROOD"  # askosferoz
    WAX_MOTH = "WAX_MOTH"  # mum kuyasi
    OTHER = "OTHER"


class Inspection(IdMixin, TimestampMixin, Base):
    """What the beekeeper saw when opening the hive. Never edited after a day; voided instead."""

    __tablename__ = "inspections"
    __table_args__ = (
        CheckConstraint("strength BETWEEN 1 AND 10", name="strength"),
        CheckConstraint("brood_frames BETWEEN 0 AND 40", name="brood_frames"),
        CheckConstraint("honey_frames BETWEEN 0 AND 40", name="honey_frames"),
        CheckConstraint("queen_cells BETWEEN 0 AND 100", name="queen_cells"),
        CheckConstraint("feed_kg IS NULL OR feed_kg > 0", name="feed_kg"),
        CheckConstraint("(voided_at IS NULL) = (void_reason IS NULL)", name="void"),
        Index("ix_inspections_hive_inspected_on", "hive_id", "inspected_on"),
        Index("ix_inspections_inspected_on", "inspected_on"),
    )

    hive_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hives.id", ondelete="RESTRICT"))
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"), index=True)
    inspected_on: Mapped[date]
    queen_seen: Mapped[bool] = mapped_column(default=False)
    eggs_seen: Mapped[bool] = mapped_column(default=False)
    queen_cells: Mapped[int] = mapped_column(
        SmallInteger, default=0
    )  # ona ari kataklari: to'dalanish belgisi
    brood_frames: Mapped[int] = mapped_column(SmallInteger, default=0)  # qurtli ramkalar
    honey_frames: Mapped[int] = mapped_column(SmallInteger, default=0)  # asalli ramkalar
    strength: Mapped[int] = mapped_column(SmallInteger)
    temper: Mapped[Temper] = mapped_column(str_enum(Temper, "temper"), default=Temper.NORMAL)
    disease: Mapped[Disease] = mapped_column(str_enum(Disease, "disease"), default=Disease.NONE)
    feed_kg: Mapped[Decimal | None] = mapped_column(QUANTITY)  # berilgan oziqa (sharbat/kandi), kg
    weather: Mapped[str] = mapped_column(String(80), default="")
    notes: Mapped[str] = mapped_column(String(2000), default="")
    next_action: Mapped[str] = mapped_column(String(300), default="")
    inspector_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    voided_at: Mapped[datetime | None]
    void_reason: Mapped[str | None] = mapped_column(String(500))

    hive: Mapped[Hive] = relationship(lazy="raise")
    inspector: Mapped[User | None] = relationship(lazy="raise")


class Treatment(IdMixin, TimestampMixin, Base):
    """Medicine given to a colony. Honey from it may not be harvested until `withdrawal_until`."""

    __tablename__ = "treatments"
    __table_args__ = (
        CheckConstraint("withdrawal_until >= treated_on", name="withdrawal"),
        CheckConstraint("(voided_at IS NULL) = (void_reason IS NULL)", name="void"),
        Index("ix_treatments_hive_withdrawal", "hive_id", "withdrawal_until"),
    )

    hive_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hives.id", ondelete="RESTRICT"))
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"), index=True)
    treated_on: Mapped[date]
    disease: Mapped[Disease] = mapped_column(str_enum(Disease, "disease"))
    medicine: Mapped[str] = mapped_column(String(120))  # Bipin, oksal kislota, Apivarol...
    dose: Mapped[str] = mapped_column(String(120), default="")
    withdrawal_until: Mapped[date]  # last day on which honey must not be taken
    notes: Mapped[str] = mapped_column(String(1000), default="")
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    voided_at: Mapped[datetime | None]
    void_reason: Mapped[str | None] = mapped_column(String(500))

    hive: Mapped[Hive] = relationship(lazy="raise")
    author: Mapped[User | None] = relationship(lazy="raise")
