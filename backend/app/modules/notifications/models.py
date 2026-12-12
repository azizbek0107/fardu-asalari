import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, CreatedAtMixin, IdMixin
from app.shared.columns import str_enum


class NotificationType(StrEnum):
    INSPECTION_DUE = "INSPECTION_DUE"
    WEAK_COLONY = "WEAK_COLONY"
    QUEENLESS = "QUEENLESS"
    DISEASE = "DISEASE"
    WITHDRAWAL_ENDED = "WITHDRAWAL_ENDED"
    DEBT = "DEBT"
    LOW_STOCK = "LOW_STOCK"
    ORDER_REQUEST = "ORDER_REQUEST"
    SYSTEM = "SYSTEM"


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class Notification(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_created_at", "created_at"),)

    type: Mapped[NotificationType] = mapped_column(str_enum(NotificationType, "type"))
    severity: Mapped[Severity] = mapped_column(str_enum(Severity, "severity"), default=Severity.INFO)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(String(500), default="")
    hive_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hives.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), index=True
    )
    branch_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("branches.id", ondelete="CASCADE"))
    # Makes generation idempotent, e.g. "inspection_due:<hive>:<last_inspected_on>".
    dedupe_key: Mapped[str | None] = mapped_column(String(160), unique=True)


class NotificationRead(Base):
    __tablename__ = "notification_reads"

    notification_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("notifications.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    read_at: Mapped[datetime]


class CustomerReminder(IdMixin, CreatedAtMixin, Base):
    """Log of debt reminders staff sent to a customer by phone, SMS or Telegram."""

    __tablename__ = "customer_reminders"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    message: Mapped[str] = mapped_column(String(500))
    sent_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
