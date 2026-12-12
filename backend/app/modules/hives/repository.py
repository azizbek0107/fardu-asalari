import uuid
from datetime import date, timedelta
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.modules.branches.models import Branch
from app.modules.hives.models import LIVE_STATUSES, Hive, HiveStatus
from app.modules.hives.schemas import HiveFilter
from app.modules.inspections.models import Treatment

OLD_QUEEN_YEARS = 2


def withdrawal_subquery(today: date) -> Any:
    """Latest running honey withdrawal date per hive (NULL when none)."""
    return (
        select(func.max(Treatment.withdrawal_until))
        .where(
            Treatment.hive_id == Hive.id,
            Treatment.voided_at.is_(None),
            Treatment.withdrawal_until >= today,
        )
        .correlate(Hive)
        .scalar_subquery()
    )


class HiveRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def summary_stmt(self, today: date) -> Select[Any]:
        return (
            select(
                Hive, Branch.name.label("branch_name"), withdrawal_subquery(today).label("withdrawal_until")
            )
            .join(Branch, Branch.id == Hive.branch_id)
            .where(Hive.archived_at.is_(None))
        )

    def list_stmt(
        self,
        today: date,
        *,
        interval_days: int,
        weak_strength: int,
        search: str | None,
        branch_id: uuid.UUID | None,
        status: HiveStatus | None,
        attention: HiveFilter | None,
        live_only: bool,
    ) -> Select[Any]:
        stmt = self.summary_stmt(today)
        if search:
            stmt = stmt.where(
                or_(
                    Hive.code.icontains(search, autoescape=True),
                    Hive.breed.icontains(search, autoescape=True),
                    Hive.notes.icontains(search, autoescape=True),
                )
            )
        if branch_id is not None:
            stmt = stmt.where(Hive.branch_id == branch_id)
        if status is not None:
            stmt = stmt.where(Hive.status == status)
        elif live_only or attention is not None:
            stmt = stmt.where(Hive.status.in_(LIVE_STATUSES))
        match attention:
            case HiveFilter.OVERDUE:
                stmt = stmt.where(overdue_condition(today, interval_days))
            case HiveFilter.WEAK:
                stmt = stmt.where(Hive.strength <= weak_strength)
            case HiveFilter.UNDER_TREATMENT:
                stmt = stmt.where(withdrawal_subquery(today).is_not(None))
            case HiveFilter.OLD_QUEEN:
                stmt = stmt.where(
                    Hive.queen_year.is_not(None), Hive.queen_year < today.year - OLD_QUEEN_YEARS + 1
                )
        return stmt.order_by(Branch.name, func.length(Hive.code), Hive.code, Hive.id)

    def summary(self, hive_id: uuid.UUID, today: date) -> Any | None:
        return self.db.execute(
            self.summary_stmt(today).where(Hive.id == hive_id).execution_options(populate_existing=True)
        ).one_or_none()

    def get(self, hive_id: uuid.UUID) -> Hive | None:
        return self.db.scalar(select(Hive).where(Hive.id == hive_id, Hive.archived_at.is_(None)))

    def lock(self, hive_id: uuid.UUID) -> Hive | None:
        return self.db.scalar(
            select(Hive)
            .where(Hive.id == hive_id, Hive.archived_at.is_(None))
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def by_code(self, code: str) -> Hive | None:
        return self.db.scalar(select(Hive).where(Hive.code == code))

    def by_qr(self, token: str) -> Hive | None:
        return self.db.scalar(select(Hive).where(Hive.qr_token == token, Hive.archived_at.is_(None)))

    def status_counts(self, branch_id: uuid.UUID | None) -> dict[HiveStatus, int]:
        stmt = select(Hive.status, func.count()).where(Hive.archived_at.is_(None)).group_by(Hive.status)
        if branch_id is not None:
            stmt = stmt.where(Hive.branch_id == branch_id)
        return {s: n for s, n in self.db.execute(stmt)}

    def attention_counts(
        self, today: date, branch_id: uuid.UUID | None, interval_days: int, weak_strength: int
    ) -> tuple[int, int, int]:
        stmt = select(
            func.count().filter(overdue_condition(today, interval_days)),
            func.count().filter(Hive.strength <= weak_strength),
            func.count().filter(withdrawal_subquery(today).is_not(None)),
        ).where(Hive.archived_at.is_(None), Hive.status.in_(LIVE_STATUSES))
        if branch_id is not None:
            stmt = stmt.where(Hive.branch_id == branch_id)
        overdue, weak, treated = self.db.execute(stmt).one()
        return overdue, weak, treated


def overdue_condition(today: date, interval_days: int) -> Any:
    limit = today - timedelta(days=interval_days)
    return or_(
        Hive.last_inspected_on < limit,
        (Hive.last_inspected_on.is_(None)) & (Hive.installed_on < limit),
    )
