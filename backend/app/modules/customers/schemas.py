import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import StringConstraints

from app.modules.customers.models import CustomerKind, CustomerStatus
from app.shared.types import ApiModel, InputModel, LongText, Name, Phone

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class CustomerSort(StrEnum):
    NEWEST = "-created_at"
    NAME = "full_name"
    DEBT = "-debt"
    PURCHASES = "-purchases"


class CustomerOut(ApiModel):
    id: uuid.UUID
    code: str
    full_name: str
    phone: str
    kind: CustomerKind
    company: str
    address: str
    notes: str
    status: CustomerStatus
    registered_on: date
    created_at: datetime
    debt: Decimal
    purchases: Decimal
    last_purchase_on: date | None


class _Fields(InputModel):
    kind: CustomerKind = CustomerKind.RETAIL
    company: Short = ""
    address: Address = ""
    notes: LongText = ""


class CustomerCreate(_Fields):
    full_name: Name
    phone: Phone


class CustomerUpdate(InputModel):
    full_name: Name | None = None
    phone: Phone | None = None
    kind: CustomerKind | None = None
    company: Short | None = None
    address: Address | None = None
    notes: LongText | None = None
    status: CustomerStatus | None = None


class CustomerRef(ApiModel):
    id: uuid.UUID
    code: str
    full_name: str
    phone: str
    kind: CustomerKind
