from typing import Annotated

from pydantic import Field, StringConstraints

from app.shared.types import ApiModel, InputModel, Name, Phone, ShortText


class SettingsOut(ApiModel):
    farm_name: str
    phone: str | None
    address: str
    currency: str
    receipt_footer: str
    inspection_interval_days: int
    weak_strength: int
    default_withdrawal_days: int
    debt_reminder_days: int
    allow_sale_on_credit: bool


class SettingsUpdate(InputModel):
    farm_name: Name
    phone: Phone | None = None
    address: ShortText = ""
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")] = "UZS"
    receipt_footer: ShortText = ""
    inspection_interval_days: Annotated[int, Field(ge=1, le=60)]
    weak_strength: Annotated[int, Field(ge=1, le=10)]
    default_withdrawal_days: Annotated[int, Field(ge=0, le=180)]
    debt_reminder_days: Annotated[int, Field(ge=1, le=90)]
    allow_sale_on_credit: bool
