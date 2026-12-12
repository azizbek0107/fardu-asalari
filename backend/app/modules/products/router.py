import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, CurrentActor, require
from app.core.permissions import P
from app.modules.products.schemas import MovementOut, ProductIn, ProductOut, StockIn
from app.modules.products.service import ProductService
from app.shared.pagination import Paging
from app.shared.types import ApiModel, Page

router = APIRouter(prefix="/products", tags=["Mahsulotlar"])
Manager = Annotated[Actor, Depends(require(P.PRODUCTS_MANAGE))]
StockKeeper = Annotated[Actor, Depends(require(P.HARVESTS_MANAGE))]


class ProductRemoved(ApiModel):
    deleted: bool
    archived: bool


@router.get("", response_model=list[ProductOut])
def list_products(db: DB, actor: CurrentActor, active_only: bool = False) -> list[ProductOut]:
    return ProductService(db, actor).find_all(active_only=active_only)


@router.post("", response_model=ProductOut, status_code=201)
def create_product(body: ProductIn, db: DB, actor: Manager) -> ProductOut:
    return ProductService(db, actor).create(body)


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: uuid.UUID, db: DB, actor: CurrentActor) -> ProductOut:
    return ProductService(db, actor).get(product_id)


@router.put("/{product_id}", response_model=ProductOut)
def replace_product(product_id: uuid.UUID, body: ProductIn, db: DB, actor: Manager) -> ProductOut:
    return ProductService(db, actor).replace(product_id, body)


@router.delete("/{product_id}", response_model=ProductRemoved)
def remove_product(product_id: uuid.UUID, db: DB, actor: Manager) -> ProductRemoved:
    deleted = ProductService(db, actor).remove(product_id)
    return ProductRemoved(deleted=deleted, archived=not deleted)


@router.post("/{product_id}/stock", response_model=ProductOut, status_code=201)
def adjust_stock(product_id: uuid.UUID, body: StockIn, db: DB, actor: StockKeeper) -> ProductOut:
    return ProductService(db, actor).adjust(product_id, body)


@router.get("/{product_id}/movements", response_model=Page[MovementOut])
def list_movements(product_id: uuid.UUID, db: DB, actor: CurrentActor, paging: Paging) -> dict[str, Any]:
    return ProductService(db, actor).movements(product_id, paging)
