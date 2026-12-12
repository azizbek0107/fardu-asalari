import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import ConflictError, NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository, search_condition
from app.modules.customers.schemas import CustomerCreate, CustomerOut, CustomerRef, CustomerUpdate
from app.shared import clock
from app.shared.pagination import PageParams, paginate

REF_LIMIT = 20


class CustomerService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.repo = CustomerRepository(db)

    def page(self, paging: PageParams, **filters: Any) -> dict[str, Any]:
        result = paginate(self.db, self.repo.list_stmt(**filters), paging, scalars=False)
        result["items"] = [self._out(row) for row in result["items"]]
        return result

    def get(self, customer_id: uuid.UUID) -> CustomerOut:
        row = self.repo.summary(customer_id)
        if row is None:
            raise NotFoundError("Mijoz topilmadi")
        return self._out(row)

    def lookup(self, term: str) -> list[CustomerRef]:
        stmt = (
            select(Customer)
            .where(Customer.deleted_at.is_(None), search_condition(term))
            .order_by(Customer.full_name)
            .limit(REF_LIMIT)
        )
        return [CustomerRef.model_validate(c) for c in self.db.scalars(stmt)]

    def create(self, data: CustomerCreate) -> CustomerOut:
        self._ensure_phone_free(data.phone)
        customer = Customer(
            **data.model_dump(), code=f"MJ-{self.repo.next_number()}", registered_on=clock.today()
        )
        self.db.add(customer)
        self.db.flush()
        audit.record(
            self.db, self.actor, "customer.created", "customer", customer.id,
            {"full_name": customer.full_name, "phone": customer.phone, "code": customer.code},
        )  # fmt: skip
        return self.get(customer.id)

    def update(self, customer_id: uuid.UUID, data: CustomerUpdate) -> CustomerOut:
        customer = self._get(customer_id)
        fields = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        if "phone" in fields and fields["phone"] != customer.phone:
            self._ensure_phone_free(fields["phone"], exclude=customer.id)
        for key, value in fields.items():
            setattr(customer, key, value)
        changes = audit.diff(customer)
        if changes:
            audit.record(self.db, self.actor, "customer.updated", "customer", customer.id, changes)
        self.db.flush()
        return self.get(customer.id)

    def delete(self, customer_id: uuid.UUID) -> None:
        """Soft delete; refused while the customer owes money. Sales and payments stay forever."""
        customer = self.repo.lock(customer_id)
        if customer is None:
            raise NotFoundError("Mijoz topilmadi")
        if self.get(customer.id).debt > 0:
            raise RuleViolationError("Mijozning qarzi bor", code="customer_has_debt")
        customer.deleted_at = clock.utcnow()
        audit.record(
            self.db, self.actor, "customer.deleted", "customer", customer.id,
            {"full_name": customer.full_name, "phone": customer.phone},
        )  # fmt: skip

    def _get(self, customer_id: uuid.UUID) -> Customer:
        customer = self.repo.get(customer_id)
        if customer is None:
            raise NotFoundError("Mijoz topilmadi")
        return customer

    def _ensure_phone_free(self, phone: str, exclude: uuid.UUID | None = None) -> None:
        existing = self.repo.by_phone(phone)
        if existing is not None and existing.id != exclude:
            raise ConflictError(
                "Bu telefon raqami bilan mijoz allaqachon mavjud",
                code="phone_taken",
                details={"customer_id": str(existing.id), "full_name": existing.full_name},
            )

    @staticmethod
    def _out(row: Any) -> CustomerOut:
        c: Customer = row.Customer
        return CustomerOut(
            **{
                f: getattr(c, f)
                for f in CustomerOut.model_fields
                if f not in {"debt", "purchases", "last_purchase_on"}
            },
            debt=row.debt,
            purchases=row.purchases,
            last_purchase_on=row.last_purchase_on,
        )
