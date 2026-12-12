import uuid
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from typing import Any

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import instance_state

from app.api.actor import Actor
from app.modules.audit.models import AuditLog

_HIDDEN = {"password_hash", "token_hash", "idempotency_key", "request_hash", "updated_at"}


def _plain(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, uuid.UUID | Decimal | date | datetime | time):
        return str(value)
    if isinstance(value, list | tuple | set):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    return value


def diff(entity: object) -> dict[str, Any]:
    """Pending column changes of an ORM object as {field: [old, new]}; call before flush."""
    changes: dict[str, Any] = {}
    state = instance_state(entity)
    for attr in state.mapper.column_attrs:
        history = state.attrs[attr.key].history
        if attr.key not in _HIDDEN and history.has_changes():
            old = history.deleted[0] if history.deleted else None
            new = history.added[0] if history.added else None
            changes[attr.key] = [_plain(old), _plain(new)]
    return changes


def record(
    db: Session,
    actor: Actor | None,
    action: str,
    entity_type: str,
    entity_id: object | None,
    changes: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor.user_id if actor else None,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            changes=_plain(changes) if changes else None,
            ip=actor.ip if actor else None,
            request_id=actor.request_id if actor else None,
        )
    )
