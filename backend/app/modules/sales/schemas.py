import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.products.models import Unit
from app.modules.sales.models import Sale, SaleStatus
from app.shared.types import ApiModel, InputModel, Money, PositiveMoney, Reason

Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class SaleItemOut(ApiModel):
    product_id: uuid.UUID
    product_name: str
    unit: Unit
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal


class SaleOut(ApiModel):
    id: uuid.UUID
    sale_no: int
    branch_id: uuid.UUID
    customer_id: uuid.UUID | None
    customer_name: str | None
    customer_code: str | None
    sold_on: date
    subtotal: Decimal
    discount: Decimal
    total: Decimal
    paid_amount: Decimal
    balance: Decimal
    status: SaleStatus
    note: str
    cancelled_at: datetime | None
    cancel_reason: str | None
    seller_name: str | None
    created_at: datetime
    items: list[SaleItemOut]

    @classmethod
    def build(cls, sale: Sale) -> "SaleOut":
        return cls(
            **{
                f: getattr(sale, f)
                for f in cls.model_fields
                if f not in {"customer_name", "customer_code", "seller_name", "items"}
            },
            customer_name=sale.customer.full_name if sale.customer else None,
            customer_code=sale.customer.code if sale.customer else None,
            seller_name=sale.seller.full_name if sale.seller else None,
            items=[
                SaleItemOut(
                    product_id=i.product_id,
                    product_name=i.product.name,
                    unit=i.product.unit,
                    quantity=i.quantity,
                    unit_price=i.unit_price,
                    line_total=i.line_total,
                )
                for i in sale.items
            ],
        )


class SaleLineIn(InputModel):
    product_id: uuid.UUID
    quantity: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=3)]
    # Empty: the product's retail price (wholesale for wholesale customers). A lower price needs sales.discount.
    unit_price: Money | None = None


class InitialPayment(InputModel):
    method_id: uuid.UUID
    amount: PositiveMoney


class SaleCreate(InputModel):
    customer_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    sold_on: date | None = None
    items: Annotated[list[SaleLineIn], Field(min_length=1, max_length=50)]
    discount: Money = Decimal(0)
    payment: InitialPayment | None = None
    note: Note = ""


class CancelIn(InputModel):
    reason: Reason
