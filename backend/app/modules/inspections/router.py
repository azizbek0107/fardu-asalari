import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.inspections.models import Disease
from app.modules.inspections.schemas import (
    InspectionCreate,
    InspectionOut,
    TreatmentCreate,
    TreatmentOut,
    VoidIn,
)
from app.modules.inspections.service import InspectionService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(tags=["Ko'riklar va davolash"])
Reader = Annotated[Actor, Depends(require(P.HIVES_READ))]
Inspector = Annotated[Actor, Depends(require(P.INSPECTIONS_CREATE))]
Healer = Annotated[Actor, Depends(require(P.TREATMENTS_MANAGE))]
Manager = Annotated[Actor, Depends(require(P.HIVES_MANAGE))]


@router.get("/inspections", response_model=Page[InspectionOut])
def list_inspections(
    db: DB,
    actor: Reader,
    paging: Paging,
    hive_id: uuid.UUID | None = None,
    branch_id: uuid.UUID | None = None,
    disease: Disease | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    include_voided: bool = False,
) -> dict[str, Any]:
    return InspectionService(db, actor).page(
        paging,
        hive_id=hive_id,
        branch_id=branch_id,
        disease=disease,
        date_from=date_from,
        date_to=date_to,
        include_voided=include_voided,
    )


@router.post("/inspections", response_model=InspectionOut, status_code=201)
def create_inspection(body: InspectionCreate, db: DB, actor: Inspector) -> InspectionOut:
    return InspectionService(db, actor).create(body)


@router.post("/inspections/{inspection_id}/void", response_model=InspectionOut)
def void_inspection(inspection_id: uuid.UUID, body: VoidIn, db: DB, actor: Manager) -> InspectionOut:
    return InspectionService(db, actor).void(inspection_id, body)


@router.get("/treatments", response_model=Page[TreatmentOut])
def list_treatments(
    db: DB,
    actor: Reader,
    paging: Paging,
    hive_id: uuid.UUID | None = None,
    branch_id: uuid.UUID | None = None,
    active_only: bool = False,
) -> dict[str, Any]:
    return InspectionService(db, actor).treatments(
        paging, hive_id=hive_id, branch_id=branch_id, active_only=active_only
    )


@router.post("/treatments", response_model=list[TreatmentOut], status_code=201)
def create_treatment(body: TreatmentCreate, db: DB, actor: Healer) -> list[TreatmentOut]:
    return InspectionService(db, actor).treat(body)


@router.post("/treatments/{treatment_id}/void", response_model=TreatmentOut)
def void_treatment(treatment_id: uuid.UUID, body: VoidIn, db: DB, actor: Healer) -> TreatmentOut:
    return InspectionService(db, actor).void_treatment(treatment_id, body)
