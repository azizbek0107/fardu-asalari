import re
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]
PositiveMoney = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]


def normalize_phone(value: str) -> str:
    """Return E.164. Nine-digit local numbers are treated as Uzbek (+998)."""
    digits = re.sub(r"[\s\-().]", "", value)
    if re.fullmatch(r"\d{9}", digits):
        digits = "+998" + digits
    elif re.fullmatch(r"998\d{9}", digits):
        digits = "+" + digits
    if not re.fullmatch(r"\+[1-9]\d{7,14}", digits):
        raise ValueError("Telefon raqami noto'g'ri (masalan: +998901234567)")
    if digits.startswith("+998") and len(digits) != 13:
        raise ValueError("O'zbekiston raqami 9 ta raqamdan iborat bo'lishi kerak")
    return digits


Phone = Annotated[str, AfterValidator(normalize_phone)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class ApiModel(BaseModel):
    """Output models: built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class InputModel(BaseModel):
    """Input models: unknown fields are rejected, which blocks mass assignment."""

    model_config = ConfigDict(extra="forbid")


class Page[T](ApiModel):
    items: list[T]
    total: int
    page: int
    page_size: int
