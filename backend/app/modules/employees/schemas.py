import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated, Self

from pydantic import AfterValidator, Field, StringConstraints, model_validator

from app.modules.employees.models import EmploymentStatus, SalaryType
from app.shared.types import ApiModel, InputModel, LongText, Money, Name, Phone
from app.shared.weekly import WeeklyRangeIn, WeeklyRangeOut, ensure_no_overlap

Position = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class EmployeeOut(ApiModel):
    id: uuid.UUID
    full_name: str
    phone: str
    position: str
    branch_id: uuid.UUID
    user_id: uuid.UUID | None
    status: EmploymentStatus
    salary_type: SalaryType
    salary_amount: Decimal
    hired_on: date
    terminated_on: date | None
    notes: str
    shifts: list[WeeklyRangeOut]


class EmployeeIn(InputModel):
    """Full representation: used for both create and replace."""

    full_name: Name
    phone: Phone
    position: Position
    branch_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    status: EmploymentStatus = EmploymentStatus.ACTIVE
    salary_type: SalaryType = SalaryType.MONTHLY
    salary_amount: Money = Decimal(0)
    hired_on: date
    terminated_on: date | None = None
    notes: LongText = ""
    shifts: Annotated[list[WeeklyRangeIn], Field(max_length=50), AfterValidator(ensure_no_overlap)] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def _consistency(self) -> Self:
        if self.terminated_on is not None and self.terminated_on < self.hired_on:
            raise ValueError("Ishdan bo'shash sanasi ishga kirishdan oldin bo'lmasligi kerak")
        if (self.status == EmploymentStatus.TERMINATED) != (self.terminated_on is not None):
            raise ValueError("Bo'shagan xodim uchun bo'shash sanasi ko'rsatiladi")
        if self.salary_type == SalaryType.PERCENT and self.salary_amount > 100:
            raise ValueError("Foiz 100 dan oshmasligi kerak")
        return self
