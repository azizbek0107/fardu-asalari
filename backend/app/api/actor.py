import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, RuleViolationError
from app.core.permissions import SUPER_ADMIN, P
from app.modules.branches.models import Branch


@dataclass(frozen=True)
class Actor:
    """Who performs the request. Services receive it instead of the HTTP request."""

    user_id: uuid.UUID
    session_id: uuid.UUID
    branch_id: uuid.UUID | None
    permissions: frozenset[str]
    roles: frozenset[str]
    ip: str
    request_id: str | None = None
    must_change_password: bool = field(default=False)

    def can(self, permission: P) -> bool:
        return permission.value in self.permissions

    @property
    def is_super_admin(self) -> bool:
        return SUPER_ADMIN in self.roles

    def require(self, permission: P) -> None:
        if not self.can(permission):
            raise ForbiddenError("Bu amal uchun ruxsatingiz yo'q", details={"permission": permission.value})

    def scope_branch(self, requested: uuid.UUID | None) -> uuid.UUID | None:
        """Branch filter for a list: staff tied to a branch never see the others."""
        if self.branch_id is None:
            return requested
        if requested is not None and requested != self.branch_id:
            raise ForbiddenError("Bu paseka ma'lumotlariga ruxsatingiz yo'q")
        return self.branch_id

    def ensure_branch(self, branch_id: uuid.UUID | None) -> None:
        if self.branch_id is not None and branch_id != self.branch_id:
            raise NotFoundError("Yozuv topilmadi")

    def working_branch(self, db: Session, requested: uuid.UUID | None) -> uuid.UUID:
        """Branch a new record is written to."""
        branch_id = self.scope_branch(requested)
        if branch_id is None:
            ids = db.scalars(select(Branch.id).where(Branch.is_active).limit(2)).all()
            if len(ids) != 1:
                raise RuleViolationError("Pasekani tanlang", code="branch_required")
            return ids[0]
        branch = db.get(Branch, branch_id)
        if branch is None or not branch.is_active:
            raise RuleViolationError("Paseka topilmadi yoki faol emas", code="branch_invalid")
        return branch_id
