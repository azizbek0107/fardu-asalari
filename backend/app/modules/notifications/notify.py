"""Write side of notifications, used by other modules."""

import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification, NotificationType, Severity


def notify(
    db: Session,
    type_: NotificationType,
    title: str,
    body: str = "",
    *,
    severity: Severity = Severity.INFO,
    hive_id: uuid.UUID | None = None,
    customer_id: uuid.UUID | None = None,
    branch_id: uuid.UUID | None = None,
    dedupe_key: str | None = None,
) -> bool:
    """Insert a notification; returns False when one with the same dedupe_key exists."""
    result = db.execute(
        insert(Notification)
        .values(
            id=uuid.uuid4(),
            type=type_,
            severity=severity,
            title=title[:160],
            body=body[:500],
            hive_id=hive_id,
            customer_id=customer_id,
            branch_id=branch_id,
            dedupe_key=dedupe_key,
        )
        .on_conflict_do_nothing(index_elements=["dedupe_key"])
        .returning(Notification.id)
    )
    return result.scalar() is not None
