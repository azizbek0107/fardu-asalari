import uuid
from datetime import date
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.modules.customers.models import Customer, CustomerKind, CustomerStatus, customer_no_seq
from app.modules.customers.schemas import CustomerSort
from app.modules.sales.models import Sale, SaleStatus


def search_condition(term: str) -> Any:
    digits = "".join(c for c in term if c.isdigit())
    conditions = [
        Customer.full_name.icontains(term, autoescape=True),
        Customer.phone.icontains(term, autoescape=True),
        Customer.code.icontains(term, autoescape=True),
        Customer.company.icontains(term, autoescape=True),
    ]
    if len(digits) >= 4:  # "90 123 45" finds +99890123...
        conditions.append(Customer.phone.icontains(digits))
    return or_(*conditions)


def _live_sales() -> Any:
    return (Sale.customer_id == Customer.id) & (Sale.status != SaleStatus.CANCELLED)


class CustomerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def summary_stmt(self) -> Select[Any]:
        """Customers with debt, purchase total and last purchase date in one query."""
        debt = (
            select(func.coalesce(func.sum(Sale.total - Sale.paid_amount), 0))
            .where(_live_sales(), Sale.paid_amount < Sale.total)
            .correlate(Customer)
            .scalar_subquery()
        )
        purchases = (
            select(func.coalesce(func.sum(Sale.total), 0))
            .where(_live_sales())
            .correlate(Customer)
            .scalar_subquery()
        )
        last = select(func.max(Sale.sold_on)).where(_live_sales()).correlate(Customer).scalar_subquery()
        return select(
            Customer, debt.label("debt"), purchases.label("purchases"), last.label("last_purchase_on")
        ).where(Customer.deleted_at.is_(None))

    def list_stmt(
        self,
        *,
        search: str | None,
        kind: CustomerKind | None,
        status: CustomerStatus | None,
        has_debt: bool,
        sort: CustomerSort,
    ) -> Select[Any]:
        stmt = self.summary_stmt()
        if search:
            stmt = stmt.where(search_condition(search))
        if kind is not None:
            stmt = stmt.where(Customer.kind == kind)
        if status is not None:
            stmt = stmt.where(Customer.status == status)
        if has_debt:
            stmt = stmt.where(
                Customer.id.in_(
                    select(Sale.customer_id).where(
                        Sale.status != SaleStatus.CANCELLED, Sale.paid_amount < Sale.total
                    )
                )
            )
        order = {
            CustomerSort.NEWEST: Customer.created_at.desc(),
            CustomerSort.NAME: func.lower(Customer.full_name).asc(),
            CustomerSort.DEBT: stmt.selected_columns.debt.desc(),
            CustomerSort.PURCHASES: stmt.selected_columns.purchases.desc(),
        }[sort]
        return stmt.order_by(order, Customer.id)

    def summary(self, customer_id: uuid.UUID) -> Any | None:
        return self.db.execute(
            self.summary_stmt().where(Customer.id == customer_id).execution_options(populate_existing=True)
        ).one_or_none()

    def get(self, customer_id: uuid.UUID) -> Customer | None:
        return self.db.scalar(
            select(Customer).where(Customer.id == customer_id, Customer.deleted_at.is_(None))
        )

    def lock(self, customer_id: uuid.UUID) -> Customer | None:
        return self.db.scalar(
            select(Customer)
            .where(Customer.id == customer_id, Customer.deleted_at.is_(None))
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def by_phone(self, phone: str) -> Customer | None:
        return self.db.scalar(select(Customer).where(Customer.phone == phone, Customer.deleted_at.is_(None)))

    def next_number(self) -> int:
        return int(self.db.scalar(customer_no_seq) or 0)

    def registered_between(self, start: date, end: date) -> int:
        return (
            self.db.scalar(
                select(func.count(Customer.id)).where(
                    Customer.registered_on >= start,
                    Customer.registered_on <= end,
                    Customer.deleted_at.is_(None),
                )
            )
            or 0
        )
