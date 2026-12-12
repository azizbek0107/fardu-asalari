import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.hives.models import HiveStatus, HiveType, Temper
from app.shared.types import ApiModel, InputModel, LongText

HiveCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        min_length=1,
        max_length=20,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9\-_/]*$",
    ),
]
Strength = Annotated[int, Field(ge=1, le=10)]
Frames = Annotated[int, Field(ge=0, le=40)]
Supers = Annotated[int, Field(ge=0, le=6)]
QueenYear = Annotated[int, Field(ge=2000, le=2100)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]


class HiveFilter(StrEnum):
    """Attention lists on the hives page."""

    OVERDUE = "OVERDUE"  # not inspected within the interval
    WEAK = "WEAK"
    UNDER_TREATMENT = "UNDER_TREATMENT"  # honey withdrawal period still running
    OLD_QUEEN = "OLD_QUEEN"  # queen older than two seasons


class HiveOut(ApiModel):
    id: uuid.UUID
    code: str
    branch_id: uuid.UUID
    branch_name: str
    hive_type: HiveType
    status: HiveStatus
    breed: str
    queen_year: int | None
    queen_marked: bool
    frames: int
    supers: int
    strength: int
    temper: Temper
    origin: str
    installed_on: date
    last_inspected_on: date | None
    days_since_inspection: int | None
    is_overdue: bool
    is_weak: bool
    withdrawal_until: date | None
    closed_on: date | None
    notes: str
    created_at: datetime


class HiveCreate(InputModel):
    code: HiveCode
    branch_id: uuid.UUID | None = None
    hive_type: HiveType = HiveType.DADANT
    breed: Short = ""
    queen_year: QueenYear | None = None
    queen_marked: bool = False
    frames: Frames = 10
    supers: Supers = 0
    strength: Strength = 5
    temper: Temper = Temper.NORMAL
    origin: Short = ""
    installed_on: date | None = None
    notes: LongText = ""


class HiveUpdate(InputModel):
    code: HiveCode | None = None
    branch_id: uuid.UUID | None = None
    hive_type: HiveType | None = None
    breed: Short | None = None
    queen_year: QueenYear | None = None
    queen_marked: bool | None = None
    frames: Frames | None = None
    supers: Supers | None = None
    strength: Strength | None = None
    temper: Temper | None = None
    origin: Short | None = None
    notes: LongText | None = None


class StatusChange(InputModel):
    """Closing statuses (sold, dead...) need a date; ACTIVE/QUEENLESS reopen the colony."""

    status: HiveStatus
    on: date | None = None
    note: LongText = ""


class HiveRef(ApiModel):
    id: uuid.UUID
    code: str
    branch_name: str
    status: HiveStatus


class StatusCount(ApiModel):
    status: HiveStatus
    count: int


class HiveSummary(ApiModel):
    total_live: int
    overdue: int
    weak: int
    under_treatment: int
    by_status: list[StatusCount]
