import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.notifications.schemas import (
    NotificationOut,
    ReminderIn,
    ReminderOut,
    UnreadOut,
)
from app.modules.notifications.service import NotificationService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/notifications", tags=["Bildirishnomalar"])
Reader = Annotated[Actor, Depends(require(P.NOTIFICATIONS_READ))]
Reminder = Annotated[Actor, Depends(require(P.NOTIFICATIONS_READ, P.CUSTOMERS_READ))]


@router.get("", response_model=Page[NotificationOut])
def list_notifications(db: DB, actor: Reader, paging: Paging, unread_only: bool = False) -> dict[str, Any]:
    return NotificationService(db, actor).page(paging, unread_only=unread_only)


@router.get("/unread-count", response_model=UnreadOut)
def unread_count(db: DB, actor: Reader) -> UnreadOut:
    return UnreadOut(unread=NotificationService(db, actor).unread())


@router.post("/read-all", status_code=204)
def read_all(db: DB, actor: Reader) -> None:
    NotificationService(db, actor).mark_read(None)


@router.post("/{notification_id}/read", status_code=204)
def read_one(notification_id: uuid.UUID, db: DB, actor: Reader) -> None:
    NotificationService(db, actor).mark_read(notification_id)


@router.get("/reminders", response_model=Page[ReminderOut])
def list_reminders(db: DB, actor: Reminder, paging: Paging) -> dict[str, Any]:
    return NotificationService(db, actor).reminders(paging)


@router.post("/reminders/{customer_id}", status_code=204)
def log_reminder(customer_id: uuid.UUID, body: ReminderIn, db: DB, actor: Reminder) -> None:
    NotificationService(db, actor).log_reminder(customer_id, body.message)
