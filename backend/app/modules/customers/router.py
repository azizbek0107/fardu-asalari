import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.customers.models import CustomerKind, CustomerStatus
from app.modules.customers.schemas import (
    CustomerCreate,
    CustomerOut,
    CustomerRef,
    CustomerSort,
    CustomerUpdate,
)
from app.modules.customers.service import CustomerService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(prefix="/customers", tags=["Mijozlar"])
Reader = Annotated[Actor, Depends(require(P.CUSTOMERS_READ))]
Editor = Annotated[Actor, Depends(require(P.CUSTOMERS_MANAGE))]
Deleter = Annotated[Actor, Depends(require(P.CUSTOMERS_DELETE))]


@router.get("", response_model=Page[CustomerOut])
def list_customers(
    db: DB,
    actor: Reader,
    paging: Paging,
    search: Annotated[str | None, Query(max_length=100)] = None,
    kind: CustomerKind | None = None,
    status: CustomerStatus | None = None,
    has_debt: bool = False,
    sort: CustomerSort = CustomerSort.NEWEST,
) -> dict[str, Any]:
    return CustomerService(db, actor).page(
        paging, search=search, kind=kind, status=status, has_debt=has_debt, sort=sort
    )


@router.get("/lookup", response_model=list[CustomerRef])
def lookup_customers(
    db: DB, actor: Reader, q: Annotated[str, Query(min_length=1, max_length=100)]
) -> list[CustomerRef]:
    return CustomerService(db, actor).lookup(q)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(body: CustomerCreate, db: DB, actor: Editor) -> CustomerOut:
    return CustomerService(db, actor).create(body)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: uuid.UUID, db: DB, actor: Reader) -> CustomerOut:
    return CustomerService(db, actor).get(customer_id)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: uuid.UUID, body: CustomerUpdate, db: DB, actor: Editor) -> CustomerOut:
    return CustomerService(db, actor).update(customer_id, body)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: uuid.UUID, db: DB, actor: Deleter) -> None:
    CustomerService(db, actor).delete(customer_id)
