import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.actor import Actor
from app.api.dependencies import DB, IdempotencyKey, require
from app.core.permissions import P
from app.modules.sales.models import SaleStatus
from app.modules.sales.schemas import CancelIn, SaleCreate, SaleOut
from app.modules.sales.service import SaleService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/sales", tags=["Sotuvlar"])
Reader = Annotated[Actor, Depends(require(P.SALES_READ))]
Seller = Annotated[Actor, Depends(require(P.SALES_CREATE))]
Canceller = Annotated[Actor, Depends(require(P.SALES_CANCEL))]


@router.get("", response_model=Page[SaleOut])
def list_sales(
    db: DB,
    actor: Reader,
    paging: Paging,
    customer_id: uuid.UUID | None = None,
    branch_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
    status: SaleStatus | None = None,
    has_debt: bool = False,
    date_from: date | None = None,
    date_to: date | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> dict[str, Any]:
    return SaleService(db, actor).page(
        paging,
        customer_id=customer_id,
        branch_id=branch_id,
        product_id=product_id,
        status=status,
        has_debt=has_debt,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )


@router.post("", response_model=SaleOut, status_code=201)
def create_sale(body: SaleCreate, db: DB, actor: Seller, key: IdempotencyKey) -> SaleOut:
    return SaleService(db, actor).create(body, key)


@router.get("/{sale_id}", response_model=SaleOut)
def get_sale(sale_id: uuid.UUID, db: DB, actor: Reader) -> SaleOut:
    return SaleService(db, actor).get(sale_id)


@router.post("/{sale_id}/cancel", response_model=SaleOut)
def cancel_sale(sale_id: uuid.UUID, body: CancelIn, db: DB, actor: Canceller) -> SaleOut:
    return SaleService(db, actor).cancel(sale_id, body)
