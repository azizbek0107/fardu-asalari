import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.hives.models import HiveStatus, Temper
from app.modules.inspections.models import Disease
from app.shared.types import ApiModel, InputModel, LongText, Reason

Count = Annotated[int, Field(ge=0, le=40)]
Text120 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]


class InspectionOut(ApiModel):
    id: uuid.UUID
    hive_id: uuid.UUID
    hive_code: str
    branch_id: uuid.UUID
    inspected_on: date
    queen_seen: bool
    eggs_seen: bool
    queen_cells: int
    brood_frames: int
    honey_frames: int
    strength: int
    temper: Temper
    disease: Disease
    feed_kg: Decimal | None
    weather: str
    notes: str
    next_action: str
    inspector_name: str | None
    voided_at: datetime | None
    void_reason: str | None
    created_at: datetime


class InspectionCreate(InputModel):
    hive_id: uuid.UUID
    inspected_on: date | None = None
    queen_seen: bool = False
    eggs_seen: bool = False
    queen_cells: Annotated[int, Field(ge=0, le=100)] = 0
    brood_frames: Count = 0
    honey_frames: Count = 0
    strength: Annotated[int, Field(ge=1, le=10)]
    temper: Temper = Temper.NORMAL
    disease: Disease = Disease.NONE
    feed_kg: Annotated[Decimal, Field(gt=0, max_digits=9, decimal_places=3)] | None = None
    weather: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""
    notes: LongText = ""
    next_action: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    # Optional: the beekeeper may mark the colony queenless (or active again) from the same form.
    set_status: HiveStatus | None = None


class VoidIn(InputModel):
    reason: Reason


class TreatmentOut(ApiModel):
    id: uuid.UUID
    hive_id: uuid.UUID
    hive_code: str
    branch_id: uuid.UUID
    treated_on: date
    disease: Disease
    medicine: str
    dose: str
    withdrawal_until: date
    is_active: bool
    notes: str
    author_name: str | None
    voided_at: datetime | None
    void_reason: str | None
    created_at: datetime


class TreatmentCreate(InputModel):
    """One record per hive; `hive_ids` lets a whole apiary be treated in one go."""

    hive_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=500)]
    treated_on: date | None = None
    disease: Disease
    medicine: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    dose: Text120 = ""
    withdrawal_days: Annotated[int, Field(ge=0, le=180)] | None = None
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
