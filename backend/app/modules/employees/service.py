import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.employees.models import Employee, EmployeeShift, EmploymentStatus
from app.modules.employees.schemas import EmployeeIn
from app.modules.users.models import User
from app.shared.pagination import PageParams, paginate


class EmployeeService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def page(
        self,
        paging: PageParams,
        *,
        search: str | None,
        branch_id: uuid.UUID | None,
        status: EmploymentStatus | None,
    ) -> dict[str, Any]:
        branch_id = self.actor.scope_branch(branch_id)
        stmt = select(Employee).order_by(Employee.full_name, Employee.id)
        if search:
            stmt = stmt.where(
                or_(
                    Employee.full_name.icontains(search, autoescape=True),
                    Employee.phone.icontains(search, autoescape=True),
                    Employee.position.icontains(search, autoescape=True),
                )
            )
        if branch_id is not None:
            stmt = stmt.where(Employee.branch_id == branch_id)
        if status is not None:
            stmt = stmt.where(Employee.status == status)
        return paginate(self.db, stmt, paging)

    def get(self, employee_id: uuid.UUID) -> Employee:
        employee = self.db.get(Employee, employee_id)
        if employee is None:
            raise NotFoundError("Xodim topilmadi")
        self.actor.ensure_branch(employee.branch_id)
        return employee

    def create(self, data: EmployeeIn) -> Employee:
        self._check_user(data.user_id)
        employee = Employee(
            **data.model_dump(exclude={"shifts", "branch_id"}),
            branch_id=self.actor.working_branch(self.db, data.branch_id),
            shifts=[EmployeeShift(**s.model_dump()) for s in data.shifts],
        )
        self.db.add(employee)
        self.db.flush()
        audit.record(
            self.db, self.actor, "employee.created", "employee", employee.id,
            data.model_dump(exclude={"shifts", "notes"}),
        )  # fmt: skip
        return employee

    def replace(self, employee_id: uuid.UUID, data: EmployeeIn) -> Employee:
        employee = self.get(employee_id)
        self._check_user(data.user_id)
        for key, value in data.model_dump(exclude={"shifts", "branch_id"}).items():
            setattr(employee, key, value)
        if data.branch_id is not None:
            employee.branch_id = self.actor.working_branch(self.db, data.branch_id)
        changes = audit.diff(employee)
        employee.shifts = [EmployeeShift(**s.model_dump()) for s in data.shifts]
        audit.record(self.db, self.actor, "employee.updated", "employee", employee.id, changes)
        self.db.flush()
        return employee

    def _check_user(self, user_id: uuid.UUID | None) -> None:
        if user_id is not None and self.db.get(User, user_id) is None:
            raise RuleViolationError("Foydalanuvchi topilmadi", code="user_invalid")
