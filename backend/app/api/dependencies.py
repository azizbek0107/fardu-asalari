import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.permissions import P
from app.core.security import decode_access_token
from app.modules.auth.models import AuthSession
from app.modules.users.models import User
from app.shared import clock

# scope="function": commit happens before the response is sent, so a client never
# receives a success status for a transaction that then fails to commit.
DB = Annotated[Session, Depends(get_db, scope="function")]

_bearer = HTTPBearer(auto_error=False)


def client_ip(request: Request) -> str:
    if get_settings().trust_proxy_headers:
        forwarded = request.headers.get("x-real-ip")
        if forwarded:
            return forwarded[:45]
    return (request.client.host if request.client else "unknown")[:45]


ClientIp = Annotated[str, Depends(client_ip)]


def get_actor_any(
    request: Request,
    db: DB,
    ip: ClientIp,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Actor:
    claims = decode_access_token(credentials.credentials) if credentials else None
    if claims is None:
        raise UnauthorizedError("Tizimga kirish talab qilinadi", headers={"WWW-Authenticate": "Bearer"})
    user = db.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            User.id == claims.user_id,
            User.is_active,
            AuthSession.id == claims.session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > clock.utcnow(),
        )
    )
    if user is None:
        raise UnauthorizedError("Sessiya yakunlangan, qayta kiring", headers={"WWW-Authenticate": "Bearer"})
    return Actor(
        user_id=user.id,
        session_id=claims.session_id,
        branch_id=user.branch_id,
        permissions=frozenset(user.permission_codes),
        roles=frozenset(user.role_codes),
        ip=ip,
        request_id=getattr(request.state, "request_id", None),
        must_change_password=user.must_change_password,
    )


AnyActor = Annotated[Actor, Depends(get_actor_any)]


def get_actor(actor: AnyActor) -> Actor:
    if actor.must_change_password:
        raise ForbiddenError("Avval parolni o'zgartiring", code="password_change_required")
    return actor


CurrentActor = Annotated[Actor, Depends(get_actor)]


def require(*permissions: P) -> Callable[[Actor], Actor]:
    """Dependency factory: the actor must hold every listed permission."""

    def dependency(actor: CurrentActor) -> Actor:
        for permission in permissions:
            actor.require(permission)
        return actor

    return dependency


IdempotencyKey = Annotated[
    str, Header(alias="Idempotency-Key", min_length=8, max_length=80, pattern=r"^[A-Za-z0-9_\-]+$")
]
OptionalBranch = uuid.UUID | None
