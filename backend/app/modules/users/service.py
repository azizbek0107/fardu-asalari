import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core import security
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, RuleViolationError
from app.core.permissions import SUPER_ADMIN
from app.modules.audit import service as audit
from app.modules.auth.repository import AuthRepository
from app.modules.auth.service import RESET_TOKEN_LIFETIME, AuthService, check_password_strength
from app.modules.branches.models import Branch
from app.modules.users.models import Permission, Role, User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import ResetTokenOut, RoleCreate, RoleUpdate, UserCreate, UserUpdate
from app.shared import clock
from app.shared.pagination import PageParams, paginate


class UserService:
    """Nobody can grant, or take over an account holding, more rights than they have themselves."""

    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.repo = UserRepository(db)

    # --- users -----------------------------------------------------------------
    def page(
        self, paging: PageParams, *, search: str | None, branch_id: uuid.UUID | None, is_active: bool | None
    ) -> dict[str, Any]:
        branch_id = self.actor.scope_branch(branch_id)
        stmt = self.repo.list_stmt(search=search, branch_id=branch_id, is_active=is_active)
        return paginate(self.db, stmt, paging)

    def create(self, data: UserCreate) -> User:
        if self.repo.username_exists(data.username):
            raise ConflictError("Bu login band", code="username_taken")
        check_password_strength(data.password, data.username)
        roles = self._assignable_roles(data.role_ids)
        branch_id = self._valid_branch(data.branch_id)
        user = User(
            username=data.username,
            full_name=data.full_name,
            phone=data.phone,
            email=data.email,
            password_hash=security.hash_password(data.password),
            must_change_password=True,
            branch_id=branch_id,
            roles=roles,
        )
        self.db.add(user)
        self.db.flush()
        audit.record(
            self.db, self.actor, "user.created", "user", user.id,
            {"username": user.username, "roles": [r.code for r in roles]},
        )  # fmt: skip
        return user

    def update(self, user_id: uuid.UUID, data: UserUpdate) -> User:
        user = self._manageable(user_id)
        fields = data.model_dump(exclude_unset=True)
        is_self = user.id == self.actor.user_id
        if is_self and (fields.get("is_active") is False or "role_ids" in fields or "branch_id" in fields):
            raise RuleViolationError(
                "O'zingizning rolingiz, pasekangiz yoki holatingizni o'zgartira olmaysiz", code="self_change"
            )
        role_ids = fields.pop("role_ids", None)
        roles = self._assignable_roles(role_ids) if role_ids is not None else None
        loses_super = roles is not None and SUPER_ADMIN not in {r.code for r in roles}
        if SUPER_ADMIN in user.role_codes and (loses_super or fields.get("is_active") is False):
            self._ensure_not_last_super_admin(user)
        if "branch_id" in fields:
            fields["branch_id"] = self._valid_branch(fields["branch_id"])
        for key, value in fields.items():
            if key in {"full_name", "is_active"} and value is None:
                continue
            setattr(user, key, value)
        changes = audit.diff(user)
        if roles is not None:
            changes["roles"] = [sorted(user.role_codes), sorted(r.code for r in roles)]
            user.roles = roles
        self.db.flush()
        if fields.get("is_active") is False:
            AuthRepository(self.db).revoke_user_sessions(user.id, clock.utcnow(), "deactivated")
        audit.record(self.db, self.actor, "user.updated", "user", user.id, changes)
        return user

    def create_reset_token(self, user_id: uuid.UUID) -> ResetTokenOut:
        user = self._manageable(user_id)
        token = AuthService(self.db).create_reset_token(self.actor, user)
        return ResetTokenOut(token=token, expires_in_minutes=int(RESET_TOKEN_LIFETIME.total_seconds() // 60))

    # --- roles -----------------------------------------------------------------
    def list_roles(self) -> Sequence[Role]:
        return self.repo.roles()

    def list_permissions(self) -> Sequence[Permission]:
        return self.repo.permissions()

    def create_role(self, data: RoleCreate) -> Role:
        if self.repo.role_by_code(data.code):
            raise ConflictError("Bu kodli rol mavjud", code="role_exists")
        role = Role(code=data.code, name=data.name, permissions=self._grantable(data.permissions))
        self.db.add(role)
        self.db.flush()
        audit.record(
            self.db, self.actor, "role.created", "role", role.id,
            {"code": role.code, "permissions": sorted(data.permissions)},
        )  # fmt: skip
        return role

    def update_role(self, role_id: uuid.UUID, data: RoleUpdate) -> Role:
        role = self._editable_role(role_id)
        if data.name is not None:
            role.name = data.name
        changes = audit.diff(role)
        if data.permissions is not None:
            permissions = self._grantable(data.permissions)
            changes["permissions"] = [sorted(p.code for p in role.permissions), sorted(data.permissions)]
            role.permissions = permissions
        self.db.flush()
        audit.record(self.db, self.actor, "role.updated", "role", role.id, changes)
        return role

    def delete_role(self, role_id: uuid.UUID) -> None:
        role = self._editable_role(role_id)
        if role.is_system:
            raise RuleViolationError("Tizim rolini o'chirib bo'lmaydi", code="system_role")
        if self.repo.role_user_count(role.id):
            raise ConflictError("Rol foydalanuvchilarga biriktirilgan", code="role_in_use")
        audit.record(self.db, self.actor, "role.deleted", "role", role.id, {"code": role.code})
        self.db.delete(role)

    # --- guards ----------------------------------------------------------------
    def _manageable(self, user_id: uuid.UUID) -> User:
        user = self.repo.get(user_id)
        if user is None:
            raise NotFoundError("Foydalanuvchi topilmadi")
        self.actor.ensure_branch(user.branch_id)
        if not user.permission_codes <= self.actor.permissions or (
            SUPER_ADMIN in user.role_codes and not self.actor.is_super_admin
        ):
            raise ForbiddenError("Bu foydalanuvchini boshqarishga ruxsatingiz yo'q", code="higher_privilege")
        return user

    def _assignable_roles(self, ids: Sequence[uuid.UUID]) -> list[Role]:
        roles = self.repo.roles(ids)
        if len(roles) != len(set(ids)):
            raise RuleViolationError("Rol topilmadi", code="role_not_found")
        for role in roles:
            codes = {p.code for p in role.permissions}
            if not codes <= self.actor.permissions or (
                role.code == SUPER_ADMIN and not self.actor.is_super_admin
            ):
                raise ForbiddenError("O'zingizda yo'q huquqni bera olmaysiz", code="privilege_escalation")
        return roles

    def _grantable(self, codes: Sequence[str]) -> list[Permission]:
        permissions = self.repo.permissions(codes)
        if len(permissions) != len(set(codes)):
            raise RuleViolationError("Noma'lum ruxsat", code="permission_not_found")
        if not {p.code for p in permissions} <= self.actor.permissions:
            raise ForbiddenError("O'zingizda yo'q huquqni bera olmaysiz", code="privilege_escalation")
        return permissions

    def _editable_role(self, role_id: uuid.UUID) -> Role:
        role = self.db.get(Role, role_id)
        if role is None:
            raise NotFoundError("Rol topilmadi")
        if role.code == SUPER_ADMIN:
            raise RuleViolationError("SUPER_ADMIN rolini o'zgartirib bo'lmaydi", code="system_role")
        if not {p.code for p in role.permissions} <= self.actor.permissions:
            raise ForbiddenError("Bu rolni o'zgartirishga ruxsatingiz yo'q", code="higher_privilege")
        return role

    def _ensure_not_last_super_admin(self, user: User) -> None:
        if [i for i in self.repo.lock_super_admins() if i != user.id] == []:
            raise RuleViolationError(
                "Oxirgi bosh administratorni o'chirib bo'lmaydi", code="last_super_admin"
            )

    def _valid_branch(self, branch_id: uuid.UUID | None) -> uuid.UUID | None:
        branch_id = self.actor.scope_branch(branch_id)
        if branch_id is not None and self.db.get(Branch, branch_id) is None:
            raise RuleViolationError("Paseka topilmadi", code="branch_invalid")
        return branch_id
