import uuid
from datetime import datetime
from typing import Annotated

from pydantic import EmailStr, Field, StringConstraints

from app.shared.types import ApiModel, InputModel, Name, Phone

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[a-z0-9._-]{3,50}$"),
]


class PermissionOut(ApiModel):
    code: str
    label: str


class RoleOut(ApiModel):
    id: uuid.UUID
    code: str
    name: str
    is_system: bool
    permissions: list[PermissionOut]


class RoleCreate(InputModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Z][A-Z0-9_]{2,39}$")]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    permissions: list[str]


class RoleUpdate(InputModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)] | None = None
    permissions: list[str] | None = None


class RoleRef(ApiModel):
    id: uuid.UUID
    code: str
    name: str


class UserOut(ApiModel):
    id: uuid.UUID
    username: str
    full_name: str
    phone: str | None
    email: str | None
    is_active: bool
    must_change_password: bool
    branch_id: uuid.UUID | None
    last_login_at: datetime | None
    created_at: datetime
    roles: list[RoleRef]


class UserCreate(InputModel):
    username: Username
    full_name: Name
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    phone: Phone | None = None
    email: EmailStr | None = None
    branch_id: uuid.UUID | None = None
    role_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=10)]


class UserUpdate(InputModel):
    full_name: Name | None = None
    phone: Phone | None = None
    email: EmailStr | None = None
    branch_id: uuid.UUID | None = None
    is_active: bool | None = None
    role_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=10)] | None = None


class ResetTokenOut(ApiModel):
    token: str
    expires_in_minutes: int
