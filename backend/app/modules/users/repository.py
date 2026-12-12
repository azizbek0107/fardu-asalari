import uuid
from collections.abc import Sequence

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.permissions import SUPER_ADMIN
from app.modules.users.models import Permission, Role, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_stmt(
        self, *, search: str | None, branch_id: uuid.UUID | None, is_active: bool | None
    ) -> Select[tuple[User]]:
        stmt = select(User).order_by(User.full_name, User.id)
        if search:
            stmt = stmt.where(
                or_(
                    User.full_name.icontains(search, autoescape=True),
                    User.username.icontains(search, autoescape=True),
                )
            )
        if branch_id is not None:
            stmt = stmt.where(User.branch_id == branch_id)
        if is_active is not None:
            stmt = stmt.where(User.is_active == is_active)
        return stmt

    def get(self, user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)

    def username_exists(self, username: str) -> bool:
        return self.db.scalar(select(User.id).where(User.username == username)) is not None

    def roles(self, ids: Sequence[uuid.UUID] | None = None) -> list[Role]:
        stmt = select(Role).order_by(Role.is_system.desc(), Role.code)
        if ids is not None:
            stmt = stmt.where(Role.id.in_(ids))
        return list(self.db.scalars(stmt))

    def role_by_code(self, code: str) -> Role | None:
        return self.db.scalar(select(Role).where(Role.code == code))

    def role_user_count(self, role_id: uuid.UUID) -> int:
        return self.db.scalar(select(func.count(User.id)).join(User.roles).where(Role.id == role_id)) or 0

    def permissions(self, codes: Sequence[str] | None = None) -> list[Permission]:
        stmt = select(Permission).order_by(Permission.code)
        if codes is not None:
            stmt = stmt.where(Permission.code.in_(codes))
        return list(self.db.scalars(stmt))

    def lock_super_admins(self) -> list[uuid.UUID]:
        """Active super admins, locked so two parallel requests cannot remove the last two."""
        return list(
            self.db.scalars(
                select(User.id)
                .join(User.roles)
                .where(Role.code == SUPER_ADMIN, User.is_active)
                .with_for_update(of=User)
            )
        )
