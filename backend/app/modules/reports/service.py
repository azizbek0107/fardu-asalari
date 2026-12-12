import csv
import io
from collections.abc import Iterator
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import RuleViolationError
from app.core.permissions import P
from app.modules.hives.models import HiveStatus
from app.modules.hives.service import HiveService
from app.modules.reports.repository import Filters, ReportRepository
from app.modules.reports.schemas import (
    BranchRow,
    CashierRow,
    DashboardOut,
    DashboardPoint,
    ExpenseRow,
    FinancialReport,
    FinancialSummary,
    GroupBy,
    MethodRow,
    MoneyPoint,
    ProductionPoint,
    ProductionReport,
    ProductionSummary,
    ProductRow,
)
from app.shared import clock

ZERO = Decimal(0)
MAX_RANGE = timedelta(days=366 * 5)
MAX_POINTS = 400
DASHBOARD_DAYS = 14


def period_start(day: date, group: GroupBy) -> date:
    match group:
        case GroupBy.DAY:
            return day
        case GroupBy.WEEK:
            return day - timedelta(days=day.weekday())
        case GroupBy.MONTH:
            return day.replace(day=1)
        case GroupBy.YEAR:
            return day.replace(month=1, day=1)


def periods(start: date, end: date, group: GroupBy) -> Iterator[date]:
    """Every period touching [start, end], so charts show gaps as zero."""
    current = period_start(start, group)
    while current <= end:
        yield current
        match group:
            case GroupBy.DAY:
                current += timedelta(days=1)
            case GroupBy.WEEK:
                current += timedelta(days=7)
            case GroupBy.MONTH:
                current = (current + timedelta(days=32)).replace(day=1)
            case GroupBy.YEAR:
                current = current.replace(year=current.year + 1)


def csv_cell(value: object) -> str:
    """Neutralize spreadsheet formulas in user-supplied text."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


class ReportService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.repo = ReportRepository(db)

    def financial(self, f: Filters, group: GroupBy) -> FinancialReport:
        f = self._prepare(f, group)
        income, refunds, count = self.repo.payment_totals(f)
        expenses = self.repo.expense_total(f)
        revenue = income - refunds
        revenue_by, expense_by = self.repo.revenue_series(f, group), self.repo.expense_series(f, group)
        return FinancialReport(
            date_from=f.date_from,
            date_to=f.date_to,
            summary=FinancialSummary(
                income=income,
                refunds=refunds,
                revenue=revenue,
                expenses=expenses,
                profit=revenue - expenses,
                payment_count=count,
                outstanding_debt=self.repo.outstanding_debt(f.branch_id),
            ),
            series=[
                MoneyPoint(period=p, revenue=revenue_by.get(p, ZERO), expenses=expense_by.get(p, ZERO))
                for p in periods(f.date_from, f.date_to, group)
            ],
            by_method=[MethodRow.model_validate(r) for r in self.repo.by_method(f)],
            by_cashier=[CashierRow.model_validate(r) for r in self.repo.by_cashier(f)],
            by_expense_category=[ExpenseRow.model_validate(r) for r in self.repo.by_expense_category(f)],
        )

    def production(self, f: Filters, group: GroupBy) -> ProductionReport:
        f = self._prepare(f, group)
        honey, harvest_count = self.repo.honey_total(f)
        sales_count, sales_amount = self.repo.sales_totals(f)
        honey_by = self.repo.honey_series(f, group)
        sold_by = self.repo.sold_honey_series(f, group)
        sales_by = self.repo.sales_series(f, group)
        inspections_by = self.repo.inspection_series(f, group)
        return ProductionReport(
            date_from=f.date_from,
            date_to=f.date_to,
            summary=ProductionSummary(
                honey_kg=honey,
                harvest_count=harvest_count,
                inspections=self.repo.inspection_count(f),
                treatments=self.repo.treatment_count(f),
                sales_count=sales_count,
                sales_amount=sales_amount,
                new_customers=self.repo.new_customers(f),
            ),
            series=[
                ProductionPoint(
                    period=p,
                    honey_kg=honey_by.get(p, ZERO),
                    sold_kg=sold_by.get(p, ZERO),
                    sales_count=sales_by.get(p, (0, ZERO))[0],
                    sales_amount=sales_by.get(p, (0, ZERO))[1],
                    inspections=inspections_by.get(p, 0),
                )
                for p in periods(f.date_from, f.date_to, group)
            ],
            by_product=[ProductRow.model_validate(r) for r in self.repo.by_product(f)],
            by_branch=[
                BranchRow(
                    branch_id=r.branch_id,
                    name=r.name,
                    live_hives=r.live_hives,
                    honey_kg=r.honey_kg,
                    honey_per_hive=(r.honey_kg / r.live_hives).quantize(Decimal("0.1"))
                    if r.live_hives
                    else ZERO,
                )
                for r in self.repo.by_branch(f)
            ],
        )

    def payments_csv(self, f: Filters) -> str:
        f = self._prepare(f, GroupBy.YEAR)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "Chek",
                "Vaqt",
                "Turi",
                "Maqsad",
                "Sotuv",
                "Mijoz kodi",
                "Mijoz",
                "Usul",
                "Summa",
                "Kassir",
                "Izoh",
            ]
        )
        for r in self.repo.payments_for_export(f):
            writer.writerow(
                [
                    r.receipt_no,
                    clock.to_local(r.paid_at).strftime("%Y-%m-%d %H:%M:%S"),
                    r.kind.value,
                    r.purpose.value,
                    r.sale_no or "",
                    csv_cell(r.code),
                    csv_cell(r.full_name),
                    csv_cell(r.method),
                    r.amount,
                    csv_cell(r.cashier),
                    csv_cell(r.note),
                ]
            )
        return "﻿" + buffer.getvalue()  # BOM: Excel opens it as UTF-8

    def dashboard(self, f_branch: Filters) -> DashboardOut:
        today = clock.today()
        branch = self.actor.scope_branch(f_branch.branch_id)
        month = Filters(today.replace(day=1), today, branch)
        season = Filters(today.replace(month=1, day=1), today, branch)
        days = Filters(today - timedelta(days=DASHBOARD_DAYS - 1), today, branch)
        hives = HiveService(self.db, self.actor).summary(branch)
        counts = {c.status: c.count for c in hives.by_status}
        sees_payments = self.actor.can(P.PAYMENTS_READ)
        sees_reports = self.actor.can(P.REPORTS_READ)
        revenue_by = self.repo.revenue_series(days, GroupBy.DAY) if sees_payments else {}
        honey_by = self.repo.honey_series(days, GroupBy.DAY)
        month_revenue = month_expenses = None
        if sees_reports:
            income, refunds, _ = self.repo.payment_totals(month)
            month_revenue, month_expenses = income - refunds, self.repo.expense_total(month)
        sales_today, _ = self.repo.sales_totals(Filters(today, today, branch))
        return DashboardOut(
            live_hives=hives.total_live,
            queenless_hives=counts.get(HiveStatus.QUEENLESS, 0),
            weak_hives=hives.weak,
            overdue_inspections=hives.overdue,
            hives_under_treatment=hives.under_treatment,
            inspections_today=self.repo.inspection_count(Filters(today, today, branch)),
            honey_kg_month=self.repo.honey_total(month)[0],
            honey_kg_season=self.repo.honey_total(season)[0],
            honey_stock_kg=self.repo.honey_stock(),
            low_stock_products=self.repo.low_stock_products(),
            sales_today=sales_today,
            today_revenue=revenue_by.get(today, ZERO) if sees_payments else None,
            month_revenue=month_revenue,
            outstanding_debt=self.repo.outstanding_debt(branch) if sees_payments else None,
            month_expenses=month_expenses,
            month_profit=(
                month_revenue - month_expenses
                if month_revenue is not None and month_expenses is not None
                else None
            ),
            last_days=[
                DashboardPoint(
                    day=p,
                    revenue=revenue_by.get(p, ZERO) if sees_payments else None,
                    honey_kg=honey_by.get(p, ZERO),
                )
                for p in periods(days.date_from, today, GroupBy.DAY)
            ],
        )

    def _prepare(self, f: Filters, group: GroupBy) -> Filters:
        if f.date_to < f.date_from or f.date_to - f.date_from > MAX_RANGE:
            raise RuleViolationError("Sana oralig'i noto'g'ri", code="range_invalid")
        if group == GroupBy.DAY and (f.date_to - f.date_from).days >= MAX_POINTS:
            raise RuleViolationError("Kunlik guruhlash uchun oraliq juda katta", code="range_too_long")
        branch = self.actor.scope_branch(f.branch_id)
        return Filters(f.date_from, f.date_to, branch, f.cashier_id, f.method_id, f.product_id)
