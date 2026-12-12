import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.inventory.schemas import ItemCreate, ItemOut, ItemUpdate, MovementIn, MovementOut
from app.modules.inventory.service import InventoryService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/inventory", tags=["Ombor"])
Reader = Annotated[Actor, Depends(require(P.INVENTORY_READ))]
Manager = Annotated[Actor, Depends(require(P.INVENTORY_MANAGE))]


@router.get("", response_model=Page[ItemOut])
def list_items(
    db: DB,
    actor: Reader,
    paging: Paging,
    search: Annotated[str | None, Query(max_length=100)] = None,
    branch_id: uuid.UUID | None = None,
    low_only: bool = False,
    active_only: bool = True,
) -> dict[str, Any]:
    return InventoryService(db, actor).page(
        paging, search=search, branch_id=branch_id, low_only=low_only, active_only=active_only
    )


@router.post("", response_model=ItemOut, status_code=201)
def create_item(body: ItemCreate, db: DB, actor: Manager) -> ItemOut:
    return InventoryService(db, actor).create(body)


@router.patch("/{item_id}", response_model=ItemOut)
def update_item(item_id: uuid.UUID, body: ItemUpdate, db: DB, actor: Manager) -> ItemOut:
    return InventoryService(db, actor).update(item_id, body)


@router.post("/{item_id}/movements", response_model=ItemOut, status_code=201)
def move_item(item_id: uuid.UUID, body: MovementIn, db: DB, actor: Manager) -> ItemOut:
    return InventoryService(db, actor).move(item_id, body)


@router.get("/{item_id}/movements", response_model=Page[MovementOut])
def list_movements(item_id: uuid.UUID, db: DB, actor: Reader, paging: Paging) -> dict[str, Any]:
    return InventoryService(db, actor).movements(item_id, paging)
