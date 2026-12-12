import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import ConflictError, NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.branches.models import Branch
from app.modules.branches.schemas import BranchCreate, BranchUpdate


class BranchService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def find_all(self, *, active_only: bool) -> Sequence[Branch]:
        """Names are needed in forms by all staff, so the list itself is not scoped."""
        stmt = select(Branch).order_by(Branch.name)
        if active_only:
            stmt = stmt.where(Branch.is_active)
        return self.db.scalars(stmt).all()

    def create(self, data: BranchCreate) -> Branch:
        self._ensure_unique(data.name)
        branch = Branch(**data.model_dump())
        self.db.add(branch)
        self.db.flush()
        audit.record(self.db, self.actor, "branch.created", "branch", branch.id, data.model_dump())
        return branch

    def update(self, branch_id: uuid.UUID, data: BranchUpdate) -> Branch:
        branch = self.db.get(Branch, branch_id)
        if branch is None:
            raise NotFoundError("Paseka topilmadi")
        fields = data.model_dump(exclude_unset=True)
        if fields.get("name"):
            self._ensure_unique(fields["name"], exclude=branch.id)
        if fields.get("is_active") is False and branch.is_active:
            active = self.db.scalar(select(func.count()).where(Branch.is_active)) or 0
            if active <= 1:
                raise RuleViolationError("Kamida bitta faol paseka bo'lishi kerak", code="last_branch")
        for key, value in fields.items():
            if value is not None or key == "phone":
                setattr(branch, key, value)
        audit.record(self.db, self.actor, "branch.updated", "branch", branch.id, audit.diff(branch))
        self.db.flush()
        return branch

    def _ensure_unique(self, name: str, exclude: uuid.UUID | None = None) -> None:
        stmt = select(Branch.id).where(func.lower(Branch.name) == name.lower())
        if exclude:
            stmt = stmt.where(Branch.id != exclude)
        if self.db.scalar(stmt) is not None:
            raise ConflictError("Bu nomdagi paseka mavjud", code="branch_exists")
