"""Read-only aggregate queries. Local calendar days follow the farm's timezone."""

import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from sqlalchemy import Date, Select, case, cast, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.branches.models import Branch
from app.modules.customers.models import Customer
from app.modules.expenses.models import Expense
from app.modules.harvests.models import Harvest
from app.modules.hives.models import LIVE_STATUSES, Hive
from app.modules.inspections.models import Inspection, Treatment
from app.modules.payments.models import Payment, PaymentKind, PaymentMethod
from app.modules.products.models import Product, ProductCategory, Unit
from app.modules.reports.schemas import GroupBy
from app.modules.sales.models import Sale, SaleItem, SaleStatus
from app.modules.users.models import User
from app.shared import clock


@dataclass(frozen=True)
class Filters:
    date_from: date
    date_to: date
    branch_id: uuid.UUID | None = None
    cashier_id: uuid.UUID | None = None
    method_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None


def local_date(column: Any) -> Any:
    return cast(func.timezone(get_settings().farm_timezone, column), Date)


def bucket(day: Any, group: GroupBy) -> Any:
    return cast(func.date_trunc(group.value, day), Date)


SIGNED = case((Payment.kind == PaymentKind.REFUND, -Payment.amount), else_=Payment.amount)
INCOME = func.coalesce(func.sum(Payment.amount).filter(Payment.kind == PaymentKind.PAYMENT), 0)
REFUNDS = func.coalesce(func.sum(Payment.amount).filter(Payment.kind == PaymentKind.REFUND), 0)


class ReportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- money -----------------------------------------------------------------
    def _payments(self, stmt: Select[Any], f: Filters) -> Select[Any]:
        stmt = stmt.where(
            Payment.paid_at >= clock.day_start(f.date_from),
            Payment.paid_at < clock.day_start(f.date_to + timedelta(days=1)),
        )
        for column, value in (
            (Payment.branch_id, f.branch_id),
            (Payment.cashier_id, f.cashier_id),
            (Payment.method_id, f.method_id),
        ):
            if value is not None:
                stmt = stmt.where(column == value)
        if f.product_id is not None:
            stmt = stmt.where(
                Payment.sale_id.in_(select(SaleItem.sale_id).where(SaleItem.product_id == f.product_id))
            )
        return stmt

    def _expenses(self, stmt: Select[Any], f: Filters) -> Select[Any]:
        stmt = stmt.where(
            Expense.voided_at.is_(None), Expense.spent_on >= f.date_from, Expense.spent_on <= f.date_to
        )
        if f.branch_id is not None:
            stmt = stmt.where(Expense.branch_id == f.branch_id)
        if f.method_id is not None:
            stmt = stmt.where(Expense.method_id == f.method_id)
        return stmt

    def payment_totals(self, f: Filters) -> Any:
        stmt = select(INCOME, REFUNDS, func.count().filter(Payment.kind == PaymentKind.PAYMENT))
        return self.db.execute(self._payments(stmt, f)).one()

    def expense_total(self, f: Filters) -> Any:
        return self.db.scalar(self._expenses(select(func.coalesce(func.sum(Expense.amount), 0)), f))

    def outstanding_debt(self, branch_id: uuid.UUID | None) -> Any:
        stmt = select(func.coalesce(func.sum(Sale.total - Sale.paid_amount), 0)).where(
            Sale.paid_amount < Sale.total,
            Sale.status != SaleStatus.CANCELLED,
        )
        if branch_id is not None:
            stmt = stmt.where(Sale.branch_id == branch_id)
        return self.db.scalar(stmt)

    def revenue_series(self, f: Filters, group: GroupBy) -> dict[date, Any]:
        period = bucket(local_date(Payment.paid_at), group).label("period")
        stmt = self._payments(select(period, func.sum(SIGNED)), f).group_by(period)
        return {p: total for p, total in self.db.execute(stmt)}

    def expense_series(self, f: Filters, group: GroupBy) -> dict[date, Any]:
        period = bucket(Expense.spent_on, group).label("period")
        stmt = self._expenses(select(period, func.sum(Expense.amount)), f).group_by(period)
        return {p: total for p, total in self.db.execute(stmt)}

    def by_method(self, f: Filters) -> Any:
        stmt = (
            select(
                PaymentMethod.id.label("method_id"),
                PaymentMethod.name,
                PaymentMethod.kind,
                func.count(Payment.id).filter(Payment.kind == PaymentKind.PAYMENT).label("count"),
                func.sum(SIGNED).label("revenue"),
            )
            .join(Payment, Payment.method_id == PaymentMethod.id)
            .group_by(PaymentMethod.id)
            .order_by(func.sum(SIGNED).desc())
        )
        return self.db.execute(self._payments(stmt, f)).all()

    def by_cashier(self, f: Filters) -> Any:
        stmt = (
            select(
                Payment.cashier_id,
                func.coalesce(User.full_name, "Tizim").label("name"),
                func.count().filter(Payment.kind == PaymentKind.PAYMENT).label("count"),
                INCOME.label("income"),
                REFUNDS.label("refunds"),
                func.sum(SIGNED).label("revenue"),
            )
            .outerjoin(User, User.id == Payment.cashier_id)
            .group_by(Payment.cashier_id, User.full_name)
            .order_by(func.sum(SIGNED).desc())
        )
        return self.db.execute(self._payments(stmt, f)).all()

    def by_expense_category(self, f: Filters) -> Any:
        stmt = (
            select(Expense.category, func.count().label("count"), func.sum(Expense.amount).label("amount"))
            .group_by(Expense.category)
            .order_by(func.sum(Expense.amount).desc())
        )
        return self.db.execute(self._expenses(stmt, f)).all()

    def payments_for_export(self, f: Filters) -> Any:
        stmt = (
            select(
                Payment.receipt_no,
                Payment.paid_at,
                Payment.kind,
                Payment.purpose,
                Customer.code,
                Customer.full_name,
                Sale.sale_no,
                PaymentMethod.name.label("method"),
                SIGNED.label("amount"),
                User.full_name.label("cashier"),
                Payment.note,
            )
            .outerjoin(Customer, Customer.id == Payment.customer_id)
            .outerjoin(Sale, Sale.id == Payment.sale_id)
            .join(PaymentMethod, PaymentMethod.id == Payment.method_id)
            .outerjoin(User, User.id == Payment.cashier_id)
            .order_by(Payment.paid_at)
        )
        return self.db.execute(self._payments(stmt, f))

    # --- production ------------------------------------------------------------
    def _harvests(self, stmt: Select[Any], f: Filters) -> Select[Any]:
        stmt = stmt.where(
            Harvest.voided_at.is_(None),
            Harvest.harvested_on >= f.date_from,
            Harvest.harvested_on <= f.date_to,
        )
        if f.branch_id is not None:
            stmt = stmt.where(Harvest.branch_id == f.branch_id)
        if f.product_id is not None:
            stmt = stmt.where(Harvest.product_id == f.product_id)
        return stmt

    def _sales(self, stmt: Select[Any], f: Filters) -> Select[Any]:
        stmt = stmt.where(
            Sale.status != SaleStatus.CANCELLED, Sale.sold_on >= f.date_from, Sale.sold_on <= f.date_to
        )
        for column, value in ((Sale.branch_id, f.branch_id), (Sale.sold_by, f.cashier_id)):
            if value is not None:
                stmt = stmt.where(column == value)
        if f.product_id is not None:
            stmt = stmt.where(
                Sale.id.in_(select(SaleItem.sale_id).where(SaleItem.product_id == f.product_id))
            )
        return stmt

    def _inspections(self, stmt: Select[Any], f: Filters) -> Select[Any]:
        stmt = stmt.where(
            Inspection.voided_at.is_(None),
            Inspection.inspected_on >= f.date_from,
            Inspection.inspected_on <= f.date_to,
        )
        return stmt.where(Inspection.branch_id == f.branch_id) if f.branch_id else stmt

    @staticmethod
    def _honey() -> Any:
        """Honey quantity in kg; other products and units are left out of "kg of honey"."""
        return (Product.category.in_([ProductCategory.HONEY, ProductCategory.COMB_HONEY])) & (
            Product.unit == Unit.KG
        )

    def honey_total(self, f: Filters) -> tuple[Any, int]:
        stmt = (
            select(func.coalesce(func.sum(Harvest.quantity), 0), func.count(Harvest.id))
            .join(Product, Product.id == Harvest.product_id)
            .where(self._honey())
        )
        total, count = self.db.execute(self._harvests(stmt, f)).one()
        return total, count

    def honey_series(self, f: Filters, group: GroupBy) -> dict[date, Any]:
        period = bucket(Harvest.harvested_on, group).label("period")
        stmt = (
            self._harvests(
                select(period, func.sum(Harvest.quantity)).join(Product, Product.id == Harvest.product_id), f
            )
            .where(self._honey())
            .group_by(period)
        )
        return {p: q for p, q in self.db.execute(stmt)}

    def sold_honey_series(self, f: Filters, group: GroupBy) -> dict[date, Any]:
        period = bucket(Sale.sold_on, group).label("period")
        stmt = (
            self._sales(
                select(period, func.sum(SaleItem.quantity))
                .select_from(Sale)
                .join(SaleItem, SaleItem.sale_id == Sale.id)
                .join(Product, Product.id == SaleItem.product_id),
                f,
            )
            .where(self._honey())
            .group_by(period)
        )
        return {p: q for p, q in self.db.execute(stmt)}

    def sales_totals(self, f: Filters) -> Any:
        return self.db.execute(
            self._sales(select(func.count(Sale.id), func.coalesce(func.sum(Sale.total), 0)), f)
        ).one()

    def sales_series(self, f: Filters, group: GroupBy) -> dict[date, tuple[int, Any]]:
        period = bucket(Sale.sold_on, group).label("period")
        stmt = self._sales(select(period, func.count(Sale.id), func.sum(Sale.total)), f).group_by(period)
        return {r[0]: (r[1], r[2]) for r in self.db.execute(stmt)}

    def inspection_count(self, f: Filters) -> int:
        return self.db.scalar(self._inspections(select(func.count(Inspection.id)), f)) or 0

    def inspection_series(self, f: Filters, group: GroupBy) -> dict[date, int]:
        period = bucket(Inspection.inspected_on, group).label("period")
        stmt = self._inspections(select(period, func.count()), f).group_by(period)
        return {r[0]: r[1] for r in self.db.execute(stmt)}

    def treatment_count(self, f: Filters) -> int:
        stmt = select(func.count(Treatment.id)).where(
            Treatment.voided_at.is_(None),
            Treatment.treated_on >= f.date_from,
            Treatment.treated_on <= f.date_to,
        )
        if f.branch_id is not None:
            stmt = stmt.where(Treatment.branch_id == f.branch_id)
        return self.db.scalar(stmt) or 0

    def new_customers(self, f: Filters) -> int:
        return (
            self.db.scalar(
                select(func.count(Customer.id)).where(
                    Customer.registered_on >= f.date_from,
                    Customer.registered_on <= f.date_to,
                    Customer.deleted_at.is_(None),
                )
            )
            or 0
        )

    def by_product(self, f: Filters) -> Any:
        harvested = (
            self._harvests(select(func.coalesce(func.sum(Harvest.quantity), 0)), f)
            .where(Harvest.product_id == Product.id)
            .correlate(Product)
            .scalar_subquery()
        )
        sold_base = self._sales(
            select(func.coalesce(func.sum(SaleItem.quantity), 0))
            .select_from(Sale)
            .join(SaleItem, SaleItem.sale_id == Sale.id),
            f,
        )
        sold = sold_base.where(SaleItem.product_id == Product.id).correlate(Product).scalar_subquery()
        amount = (
            self._sales(
                select(func.coalesce(func.sum(SaleItem.line_total), 0))
                .select_from(Sale)
                .join(SaleItem, SaleItem.sale_id == Sale.id),
                f,
            )
            .where(SaleItem.product_id == Product.id)
            .correlate(Product)
            .scalar_subquery()
        )
        stmt = select(
            Product.id.label("product_id"),
            Product.name,
            Product.unit,
            harvested.label("harvested"),
            sold.label("sold"),
            amount.label("sales_amount"),
            Product.stock,
        ).order_by(Product.category, Product.name)
        if f.product_id is not None:
            stmt = stmt.where(Product.id == f.product_id)
        rows = self.db.execute(stmt).all()
        return [r for r in rows if r.harvested or r.sold or r.stock]

    def by_branch(self, f: Filters) -> Any:
        live = (
            select(func.count(Hive.id))
            .where(Hive.branch_id == Branch.id, Hive.archived_at.is_(None), Hive.status.in_(LIVE_STATUSES))
            .correlate(Branch)
            .scalar_subquery()
        )
        honey = (
            self._harvests(
                select(func.coalesce(func.sum(Harvest.quantity), 0)).join(
                    Product, Product.id == Harvest.product_id
                ),
                Filters(f.date_from, f.date_to, None, None, None, f.product_id),
            )
            .where(Harvest.branch_id == Branch.id, self._honey())
            .correlate(Branch)
            .scalar_subquery()
        )
        stmt = select(
            Branch.id.label("branch_id"), Branch.name, live.label("live_hives"), honey.label("honey_kg")
        ).where(Branch.is_active)
        if f.branch_id is not None:
            stmt = stmt.where(Branch.id == f.branch_id)
        return self.db.execute(stmt.order_by(Branch.name)).all()

    # --- dashboard -------------------------------------------------------------
    def honey_stock(self) -> Any:
        return self.db.scalar(
            select(func.coalesce(func.sum(Product.stock), 0)).where(self._honey(), Product.is_active)
        )

    def low_stock_products(self) -> int:
        return (
            self.db.scalar(
                select(func.count(Product.id)).where(
                    Product.is_active, Product.min_stock > 0, Product.stock <= Product.min_stock
                )
            )
            or 0
        )
