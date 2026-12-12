import uuid
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.modules.expenses.models import ExpenseCategory
from app.modules.payments.models import MethodKind
from app.modules.products.models import Unit
from app.shared.types import ApiModel


class GroupBy(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


class FinancialSummary(ApiModel):
    income: Decimal
    refunds: Decimal
    revenue: Decimal  # income - refunds
    expenses: Decimal
    profit: Decimal
    payment_count: int
    outstanding_debt: Decimal


class MoneyPoint(ApiModel):
    period: date
    revenue: Decimal
    expenses: Decimal


class MethodRow(ApiModel):
    method_id: uuid.UUID
    name: str
    kind: MethodKind
    count: int
    revenue: Decimal


class CashierRow(ApiModel):
    cashier_id: uuid.UUID | None
    name: str
    count: int
    income: Decimal
    refunds: Decimal
    revenue: Decimal


class ExpenseRow(ApiModel):
    category: ExpenseCategory
    count: int
    amount: Decimal


class FinancialReport(ApiModel):
    date_from: date
    date_to: date
    summary: FinancialSummary
    series: list[MoneyPoint]
    by_method: list[MethodRow]
    by_cashier: list[CashierRow]
    by_expense_category: list[ExpenseRow]


class ProductionPoint(ApiModel):
    period: date
    honey_kg: Decimal
    sold_kg: Decimal
    sales_count: int
    sales_amount: Decimal
    inspections: int


class ProductRow(ApiModel):
    product_id: uuid.UUID
    name: str
    unit: Unit
    harvested: Decimal
    sold: Decimal
    sales_amount: Decimal
    stock: Decimal


class BranchRow(ApiModel):
    branch_id: uuid.UUID
    name: str
    live_hives: int
    honey_kg: Decimal
    honey_per_hive: Decimal


class ProductionSummary(ApiModel):
    honey_kg: Decimal
    harvest_count: int
    inspections: int
    treatments: int
    sales_count: int
    sales_amount: Decimal
    new_customers: int


class ProductionReport(ApiModel):
    date_from: date
    date_to: date
    summary: ProductionSummary
    series: list[ProductionPoint]
    by_product: list[ProductRow]
    by_branch: list[BranchRow]


class DashboardPoint(ApiModel):
    day: date
    revenue: Decimal | None
    honey_kg: Decimal


class DashboardOut(ApiModel):
    """Money fields are null for staff who may not see them."""

    live_hives: int
    queenless_hives: int
    weak_hives: int
    overdue_inspections: int
    hives_under_treatment: int
    inspections_today: int
    honey_kg_month: Decimal
    honey_kg_season: Decimal
    honey_stock_kg: Decimal
    low_stock_products: int
    sales_today: int
    today_revenue: Decimal | None
    month_revenue: Decimal | None
    outstanding_debt: Decimal | None
    month_expenses: Decimal | None
    month_profit: Decimal | None
    last_days: list[DashboardPoint]
