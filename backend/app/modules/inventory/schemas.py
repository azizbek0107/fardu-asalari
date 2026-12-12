import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import BeforeValidator, Field, StringConstraints, model_validator

from app.modules.inventory.models import MovementType
from app.shared.types import ApiModel, InputModel, Money, Name

Quantity = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]
Sku = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)] | None,
    BeforeValidator(lambda v: None if isinstance(v, str) and not v.strip() else v),
]
Unit = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class ItemOut(ApiModel):
    id: uuid.UUID
    name: str
    sku: str | None
    unit: str
    branch_id: uuid.UUID
    quantity: Decimal
    min_quantity: Decimal
    sale_price: Decimal
    is_active: bool
    is_low: bool = False


class ItemCreate(InputModel):
    name: Name
    sku: Sku = None
    unit: Unit = "dona"
    branch_id: uuid.UUID | None = None
    min_quantity: Quantity = Decimal(0)
    sale_price: Money = Decimal(0)


class ItemUpdate(InputModel):
    name: Name | None = None
    sku: Sku = None
    unit: Unit | None = None
    min_quantity: Quantity | None = None
    sale_price: Money | None = None
    is_active: bool | None = None


class MovementIn(InputModel):
    """`quantity` is the amount moved; for ADJUSTMENT it is the counted stock."""

    type: MovementType
    quantity: Quantity
    unit_price: Money | None = None
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""

    @model_validator(mode="after")
    def _positive(self) -> Self:
        if self.type != MovementType.ADJUSTMENT and self.quantity <= 0:
            raise ValueError("Miqdor noldan katta bo'lishi kerak")
        return self


class MovementOut(ApiModel):
    id: uuid.UUID
    type: MovementType
    delta: Decimal
    quantity_after: Decimal
    unit_price: Decimal | None
    note: str
    author_name: str | None
    created_at: datetime
