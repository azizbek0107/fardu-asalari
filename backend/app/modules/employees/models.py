import uuid
from datetime import date, time
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, IdMixin, TimestampMixin
from app.shared.columns import MONEY, str_enum


class EmploymentStatus(StrEnum):
    ACTIVE = "ACTIVE"
    ON_LEAVE = "ON_LEAVE"
    TERMINATED = "TERMINATED"


class SalaryType(StrEnum):
    MONTHLY = "MONTHLY"
    HOURLY = "HOURLY"
    PER_DAY = "PER_DAY"
    PERCENT = "PERCENT"


class Employee(IdMixin, TimestampMixin, Base):
    __tablename__ = "employees"
    __table_args__ = (
        CheckConstraint("salary_amount >= 0", name="salary_amount"),
        CheckConstraint("salary_type <> 'PERCENT' OR salary_amount <= 100", name="salary_percent"),
        CheckConstraint("terminated_on IS NULL OR terminated_on >= hired_on", name="dates"),
    )

    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(20))
    position: Mapped[str] = mapped_column(String(80))
    branch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("branches.id", ondelete="RESTRICT"), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    status: Mapped[EmploymentStatus] = mapped_column(
        str_enum(EmploymentStatus, "status"), default=EmploymentStatus.ACTIVE
    )
    salary_type: Mapped[SalaryType] = mapped_column(
        str_enum(SalaryType, "salary_type"), default=SalaryType.MONTHLY
    )
    salary_amount: Mapped[Decimal] = mapped_column(MONEY, default=Decimal(0))
    hired_on: Mapped[date]
    terminated_on: Mapped[date | None]
    notes: Mapped[str] = mapped_column(String(2000), default="")
    shifts: Mapped[list["EmployeeShift"]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", order_by="EmployeeShift.weekday"
    )


class EmployeeShift(IdMixin, Base):
    """Weekly work schedule of an employee."""

    __tablename__ = "employee_shifts"
    __table_args__ = (
        CheckConstraint("weekday BETWEEN 1 AND 7", name="weekday"),
        CheckConstraint("end_time > start_time", name="times"),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True)
    weekday: Mapped[int] = mapped_column(SmallInteger)
    start_time: Mapped[time]
    end_time: Mapped[time]
