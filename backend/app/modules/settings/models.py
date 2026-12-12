from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, IdMixin, TimestampMixin


class FarmSettings(IdMixin, TimestampMixin, Base):
    """Single row (enforced by the unique constant column)."""

    __tablename__ = "farm_settings"
    __table_args__ = (
        CheckConstraint("singleton", name="singleton"),
        CheckConstraint("inspection_interval_days BETWEEN 1 AND 60", name="inspection_interval_days"),
        CheckConstraint("weak_strength BETWEEN 1 AND 10", name="weak_strength"),
        CheckConstraint("default_withdrawal_days BETWEEN 0 AND 180", name="default_withdrawal_days"),
        CheckConstraint("debt_reminder_days BETWEEN 1 AND 90", name="debt_reminder_days"),
    )

    singleton: Mapped[bool] = mapped_column(default=True, unique=True)
    farm_name: Mapped[str] = mapped_column(String(120), default="AsalAri Pro")
    phone: Mapped[str | None] = mapped_column(String(20))
    address: Mapped[str] = mapped_column(String(200), default="")
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    receipt_footer: Mapped[str] = mapped_column(String(200), default="")
    # A hive not inspected for this many days shows up as "overdue".
    inspection_interval_days: Mapped[int] = mapped_column(default=10)
    # Colony strength (1..10) at or below which a hive is reported as weak.
    weak_strength: Mapped[int] = mapped_column(default=4)
    # Suggested honey withdrawal period after a treatment, when the form leaves it empty.
    default_withdrawal_days: Mapped[int] = mapped_column(default=14)
    # Unpaid sales older than this are announced as debt.
    debt_reminder_days: Mapped[int] = mapped_column(default=3)
    allow_sale_on_credit: Mapped[bool] = mapped_column(default=True)
