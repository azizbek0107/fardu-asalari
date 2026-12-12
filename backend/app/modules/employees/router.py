import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.employees.models import Employee, EmploymentStatus
from app.modules.employees.schemas import EmployeeIn, EmployeeOut
from app.modules.employees.service import EmployeeService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/employees", tags=["Xodimlar"])
Manager = Annotated[Actor, Depends(require(P.EMPLOYEES_MANAGE))]


@router.get("", response_model=Page[EmployeeOut])
def list_employees(
    db: DB,
    actor: Manager,
    paging: Paging,
    search: Annotated[str | None, Query(max_length=100)] = None,
    branch_id: uuid.UUID | None = None,
    status: EmploymentStatus | None = None,
) -> dict[str, Any]:
    return EmployeeService(db, actor).page(paging, search=search, branch_id=branch_id, status=status)


@router.post("", response_model=EmployeeOut, status_code=201)
def create_employee(body: EmployeeIn, db: DB, actor: Manager) -> Employee:
    return EmployeeService(db, actor).create(body)


@router.get("/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: uuid.UUID, db: DB, actor: Manager) -> Employee:
    return EmployeeService(db, actor).get(employee_id)


@router.put("/{employee_id}", response_model=EmployeeOut)
def replace_employee(employee_id: uuid.UUID, body: EmployeeIn, db: DB, actor: Manager) -> Employee:
    return EmployeeService(db, actor).replace(employee_id, body)
