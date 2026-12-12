import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.hives.models import HiveStatus
from app.modules.hives.schemas import (
    HiveCreate,
    HiveFilter,
    HiveOut,
    HiveRef,
    HiveSummary,
    HiveUpdate,
    StatusChange,
)
from app.modules.hives.service import HiveService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/hives", tags=["Ari oilalari"])
Reader = Annotated[Actor, Depends(require(P.HIVES_READ))]
Manager = Annotated[Actor, Depends(require(P.HIVES_MANAGE))]


@router.get("", response_model=Page[HiveOut])
def list_hives(
    db: DB,
    actor: Reader,
    paging: Paging,
    search: Annotated[str | None, Query(max_length=100)] = None,
    branch_id: uuid.UUID | None = None,
    status: HiveStatus | None = None,
    attention: HiveFilter | None = None,
    live_only: bool = True,
) -> dict[str, Any]:
    return HiveService(db, actor).page(
        paging, search=search, branch_id=branch_id, status=status, attention=attention, live_only=live_only
    )


@router.get("/refs", response_model=list[HiveRef])
def hive_refs(db: DB, actor: Reader, branch_id: uuid.UUID | None = None) -> list[HiveRef]:
    return HiveService(db, actor).refs(branch_id)


@router.get("/summary", response_model=HiveSummary)
def hive_summary(db: DB, actor: Reader, branch_id: uuid.UUID | None = None) -> HiveSummary:
    return HiveService(db, actor).summary(branch_id)


@router.get("/scan/{code}", response_model=HiveOut)
def scan_hive(code: str, db: DB, actor: Reader) -> HiveOut:
    """Open a hive by the QR label or the number painted on the box."""
    return HiveService(db, actor).by_qr(code[:60])


@router.post("", response_model=HiveOut, status_code=201)
def create_hive(body: HiveCreate, db: DB, actor: Manager) -> HiveOut:
    return HiveService(db, actor).create(body)


@router.get("/{hive_id}", response_model=HiveOut)
def get_hive(hive_id: uuid.UUID, db: DB, actor: Reader) -> HiveOut:
    return HiveService(db, actor).get(hive_id)


@router.patch("/{hive_id}", response_model=HiveOut)
def update_hive(hive_id: uuid.UUID, body: HiveUpdate, db: DB, actor: Manager) -> HiveOut:
    return HiveService(db, actor).update(hive_id, body)


@router.post("/{hive_id}/status", response_model=HiveOut)
def change_status(hive_id: uuid.UUID, body: StatusChange, db: DB, actor: Manager) -> HiveOut:
    return HiveService(db, actor).change_status(hive_id, body)


@router.delete("/{hive_id}", status_code=204)
def archive_hive(hive_id: uuid.UUID, db: DB, actor: Manager) -> None:
    HiveService(db, actor).archive(hive_id)


@router.get("/{hive_id}/qr.svg", response_class=Response)
def hive_qr(hive_id: uuid.UUID, db: DB, actor: Reader) -> Response:
    return Response(HiveService(db, actor).qr_svg(hive_id), media_type="image/svg+xml")


@router.post("/{hive_id}/rotate-qr", status_code=204)
def rotate_qr(hive_id: uuid.UUID, db: DB, actor: Manager) -> None:
    HiveService(db, actor).rotate_qr(hive_id)
