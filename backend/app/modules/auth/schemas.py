import uuid
from datetime import datetime
from typing import Annotated

from pydantic import EmailStr, StringConstraints

from app.shared.types import ApiModel, InputModel, Phone

Password = Annotated[str, StringConstraints(min_length=1, max_length=128)]


class LoginIn(InputModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    password: Password


class TokenOut(ApiModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int


class MeOut(ApiModel):
    id: uuid.UUID
    username: str
    full_name: str
    branch_id: uuid.UUID | None
    must_change_password: bool
    has_pin: bool
    roles: list[str]
    permissions: list[str]


Pin = Annotated[str, StringConstraints(pattern=r"^\d{4}$")]


class PinIn(InputModel):
    pin: Pin


class PinSetIn(InputModel):
    """Setting the first PIN needs nothing more; replacing an existing one needs the password."""

    pin: Pin
    password: Annotated[str, StringConstraints(max_length=128)] | None = None


class ChangePasswordIn(InputModel):
    current_password: Password
    new_password: Password


class ResetConfirmIn(InputModel):
    token: Annotated[str, StringConstraints(min_length=20, max_length=200)]
    new_password: Password


class AuthSessionOut(ApiModel):
    id: uuid.UUID
    ip: str | None
    user_agent: str | None
    created_at: datetime
    last_used_at: datetime
    is_current: bool


class ResetCodeRequestIn(InputModel):
    email: EmailStr
    phone: Phone


class ResetCodeConfirmIn(InputModel):
    email: EmailStr
    phone: Phone
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")]
    new_password: Password


class ResetCodeRequestOut(ApiModel):
    message: str
    expires_in_minutes: int
