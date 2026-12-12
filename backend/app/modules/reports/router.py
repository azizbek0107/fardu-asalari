import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.reports.repository import Filters
from app.modules.reports.schemas import DashboardOut, FinancialReport, GroupBy, ProductionReport
from app.modules.reports.service import ReportService
from app.shared import clock

router = APIRouter(tags=["Hisobotlar"])
Reader = Annotated[Actor, Depends(require(P.REPORTS_READ))]


def report_filters(
    date_from: date,
    date_to: date,
    branch_id: uuid.UUID | None = None,
    cashier_id: uuid.UUID | None = None,
    method_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
) -> Filters:
    return Filters(date_from, date_to, branch_id, cashier_id, method_id, product_id)


ReportFilters = Annotated[Filters, Depends(report_filters)]


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(
    db: DB,
    actor: Annotated[Actor, Depends(require(P.DASHBOARD_READ))],
    branch_id: uuid.UUID | None = None,
) -> DashboardOut:
    today = clock.today()
    return ReportService(db, actor).dashboard(Filters(today, today, branch_id))


@router.get("/reports/financial", response_model=FinancialReport)
def financial_report(
    db: DB, actor: Reader, filters: ReportFilters, group_by: GroupBy = GroupBy.DAY
) -> FinancialReport:
    return ReportService(db, actor).financial(filters, group_by)


@router.get("/reports/production", response_model=ProductionReport)
def production_report(
    db: DB, actor: Reader, filters: ReportFilters, group_by: GroupBy = GroupBy.DAY
) -> ProductionReport:
    return ReportService(db, actor).production(filters, group_by)


@router.get("/reports/payments.csv", response_class=Response)
def payments_csv(db: DB, actor: Reader, filters: ReportFilters) -> Response:
    content = ReportService(db, actor).payments_csv(filters)
    name = f"payments_{filters.date_from}_{filters.date_to}.csv"
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
