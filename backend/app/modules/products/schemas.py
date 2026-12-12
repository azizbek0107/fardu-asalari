import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import Field, StringConstraints, model_validator

from app.modules.products.models import MovementType, ProductCategory, Unit
from app.shared.types import ApiModel, InputModel, Money

Quantity = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]
ProductName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Text500 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class ProductOut(ApiModel):
    id: uuid.UUID
    name: str
    category: ProductCategory
    unit: Unit
    price: Decimal
    wholesale_price: Decimal | None
    stock: Decimal
    min_stock: Decimal
    is_low: bool = False
    description: str
    is_public: bool
    is_active: bool
    created_at: datetime


class ProductIn(InputModel):
    """Full representation: used for both create and replace."""

    name: ProductName
    category: ProductCategory = ProductCategory.HONEY
    unit: Unit = Unit.KG
    price: Money
    wholesale_price: Money | None = None
    min_stock: Quantity = Decimal(0)
    description: Text500 = ""
    is_public: bool = True
    is_active: bool = True
    # Stock in the warehouse. On create: the opening stock (may stay 0). On replace: None keeps it;
    # a number is the counted stock and is recorded as an ADJUSTMENT movement, like an inventory count.
    stock: Quantity | None = None


class StockIn(InputModel):
    """Manual movements only. `quantity` is the amount written off, or the counted stock."""

    type: MovementType
    quantity: Quantity
    note: Text500 = ""

    @model_validator(mode="after")
    def _manual(self) -> Self:
        if self.type not in (MovementType.ADJUSTMENT, MovementType.WRITE_OFF):
            raise ValueError("Qo'lda faqat inventarizatsiya yoki hisobdan chiqarish mumkin")
        if self.type == MovementType.WRITE_OFF and self.quantity <= 0:
            raise ValueError("Miqdor noldan katta bo'lishi kerak")
        return self


class MovementOut(ApiModel):
    id: uuid.UUID
    type: MovementType
    delta: Decimal
    stock_after: Decimal
    harvest_id: uuid.UUID | None
    sale_id: uuid.UUID | None
    note: str
    author_name: str | None
    created_at: datetime
