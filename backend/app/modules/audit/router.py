import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.audit.models import AuditLog
from app.modules.users.models import User
from app.shared.pagination import Paging, paginate
from app.shared.types import ApiModel, Page

router = APIRouter(prefix="/audit-logs", tags=["Audit"])


class AuditLogOut(ApiModel):
    id: uuid.UUID
    created_at: datetime
    actor_name: str | None
    action: str
    entity_type: str
    entity_id: str | None
    changes: dict[str, Any] | None
    ip: str | None


@router.get("", response_model=Page[AuditLogOut])
def list_audit_logs(
    db: DB,
    paging: Paging,
    _: Annotated[Actor, Depends(require(P.AUDIT_READ))],
    entity_type: Annotated[str | None, Query(max_length=40)] = None,
    entity_id: Annotated[str | None, Query(max_length=64)] = None,
    actor_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    stmt = (
        select(
            AuditLog.id,
            AuditLog.created_at,
            User.full_name.label("actor_name"),
            AuditLog.action,
            AuditLog.entity_type,
            AuditLog.entity_id,
            AuditLog.changes,
            AuditLog.ip,
        )
        .outerjoin(User, User.id == AuditLog.actor_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id)
    )
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(AuditLog.entity_id == entity_id)
    if actor_id:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    return paginate(db, stmt, paging, scalars=False)
