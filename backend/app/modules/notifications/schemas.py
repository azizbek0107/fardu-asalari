import uuid
from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from app.modules.customers.schemas import CustomerOut
from app.modules.notifications.models import NotificationType, Severity
from app.shared.types import ApiModel, InputModel


class NotificationOut(ApiModel):
    id: uuid.UUID
    type: NotificationType
    severity: Severity
    title: str
    body: str
    hive_id: uuid.UUID | None
    customer_id: uuid.UUID | None
    created_at: datetime
    is_read: bool


class UnreadOut(ApiModel):
    unread: int


class ReminderOut(ApiModel):
    customer: CustomerOut
    suggested_message: str
    last_reminded_at: datetime | None


class ReminderIn(InputModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
