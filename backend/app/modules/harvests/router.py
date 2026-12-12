import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.harvests.schemas import HarvestCreate, HarvestOut, HarvestTotals
from app.modules.harvests.service import HarvestService
from app.modules.inspections.schemas import VoidIn
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/harvests", tags=["Hosil"])
Reader = Annotated[Actor, Depends(require(P.HARVESTS_READ))]
Manager = Annotated[Actor, Depends(require(P.HARVESTS_MANAGE))]


@router.get("", response_model=Page[HarvestOut])
def list_harvests(
    db: DB,
    actor: Reader,
    paging: Paging,
    branch_id: uuid.UUID | None = None,
    hive_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    include_voided: bool = False,
) -> dict[str, Any]:
    return HarvestService(db, actor).page(
        paging,
        branch_id=branch_id,
        hive_id=hive_id,
        product_id=product_id,
        date_from=date_from,
        date_to=date_to,
        include_voided=include_voided,
    )


@router.get("/totals", response_model=HarvestTotals)
def harvest_totals(
    db: DB, actor: Reader, date_from: date, date_to: date, branch_id: uuid.UUID | None = None
) -> HarvestTotals:
    return HarvestService(db, actor).totals(branch_id=branch_id, date_from=date_from, date_to=date_to)


@router.post("", response_model=HarvestOut, status_code=201)
def create_harvest(body: HarvestCreate, db: DB, actor: Manager) -> HarvestOut:
    return HarvestService(db, actor).create(body)


@router.get("/{harvest_id}", response_model=HarvestOut)
def get_harvest(harvest_id: uuid.UUID, db: DB, actor: Reader) -> HarvestOut:
    return HarvestService(db, actor).get(harvest_id)


@router.post("/{harvest_id}/void", response_model=HarvestOut)
def void_harvest(harvest_id: uuid.UUID, body: VoidIn, db: DB, actor: Manager) -> HarvestOut:
    return HarvestService(db, actor).void(harvest_id, body)
