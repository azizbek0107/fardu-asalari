import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.products.models import Unit
from app.shared.types import ApiModel, InputModel


class HarvestOut(ApiModel):
    id: uuid.UUID
    branch_id: uuid.UUID
    branch_name: str
    hive_id: uuid.UUID | None
    hive_code: str | None
    product_id: uuid.UUID
    product_name: str
    unit: Unit
    harvested_on: date
    quantity: Decimal
    moisture: Decimal | None
    frames: int | None
    note: str
    author_name: str | None
    voided_at: datetime | None
    void_reason: str | None
    created_at: datetime


class HarvestCreate(InputModel):
    """Either `hive_id` (from one colony) or `branch_id` (pooled from the whole apiary)."""

    hive_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    product_id: uuid.UUID
    harvested_on: date | None = None
    quantity: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=3)]
    moisture: Annotated[Decimal, Field(ge=10, le=30, max_digits=5, decimal_places=2)] | None = None
    frames: Annotated[int, Field(ge=1, le=400)] | None = None
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class ProductTotal(ApiModel):
    product_id: uuid.UUID
    product_name: str
    unit: Unit
    quantity: Decimal
    count: int


class HiveTotal(ApiModel):
    hive_id: uuid.UUID
    hive_code: str
    quantity: Decimal


class HarvestTotals(ApiModel):
    date_from: date
    date_to: date
    by_product: list[ProductTotal]
    top_hives: list[HiveTotal]
