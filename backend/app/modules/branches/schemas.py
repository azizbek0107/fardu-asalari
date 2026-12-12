import uuid

from app.shared.types import ApiModel, InputModel, Name, Phone, ShortText


class BranchOut(ApiModel):
    id: uuid.UUID
    name: str
    address: str
    phone: str | None
    is_active: bool


class BranchCreate(InputModel):
    name: Name
    address: ShortText = ""
    phone: Phone | None = None


class BranchUpdate(InputModel):
    name: Name | None = None
    address: ShortText | None = None
    phone: Phone | None = None
    is_active: bool | None = None
