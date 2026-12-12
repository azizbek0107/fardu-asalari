import secrets
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import ConflictError, NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.branches.models import Branch
from app.modules.hives.models import LIVE_STATUSES, Hive, HiveStatus
from app.modules.hives.repository import HiveRepository
from app.modules.hives.schemas import (
    HiveCreate,
    HiveOut,
    HiveRef,
    HiveSummary,
    HiveUpdate,
    StatusChange,
    StatusCount,
)
from app.modules.settings.service import load_settings
from app.shared import clock
from app.shared.pagination import PageParams, paginate
from app.shared.qr import generate_qr_svg


def new_qr_token() -> str:
    return "AA" + secrets.token_hex(12).upper()


class HiveService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.repo = HiveRepository(db)
        self.today = clock.today()

    # --- queries ---------------------------------------------------------------
    def page(self, paging: PageParams, *, branch_id: uuid.UUID | None, **filters: Any) -> dict[str, Any]:
        s = load_settings(self.db)
        stmt = self.repo.list_stmt(
            self.today,
            interval_days=s.inspection_interval_days,
            weak_strength=s.weak_strength,
            branch_id=self.actor.scope_branch(branch_id),
            **filters,
        )
        result = paginate(self.db, stmt, paging, scalars=False)
        result["items"] = [
            self._out(row, s.inspection_interval_days, s.weak_strength) for row in result["items"]
        ]
        return result

    def get(self, hive_id: uuid.UUID) -> HiveOut:
        row = self.repo.summary(hive_id, self.today)
        if row is None:
            raise NotFoundError("Uya topilmadi")
        self.actor.ensure_branch(row.Hive.branch_id)
        s = load_settings(self.db)
        return self._out(row, s.inspection_interval_days, s.weak_strength)

    def by_qr(self, token: str) -> HiveOut:
        hive = self.repo.by_qr(token.strip()) or self.repo.by_code(token.strip().upper())
        if hive is None or hive.archived_at is not None:
            raise NotFoundError("Bu kod bo'yicha uya topilmadi")
        return self.get(hive.id)

    def refs(self, branch_id: uuid.UUID | None) -> list[HiveRef]:
        """Compact list for pickers: every live hive."""
        stmt = (
            select(Hive.id, Hive.code, Branch.name.label("branch_name"), Hive.status)
            .join(Branch, Branch.id == Hive.branch_id)
            .where(Hive.archived_at.is_(None), Hive.status.in_(LIVE_STATUSES))
            .order_by(Branch.name, Hive.code)
        )
        scope = self.actor.scope_branch(branch_id)
        if scope is not None:
            stmt = stmt.where(Hive.branch_id == scope)
        return [HiveRef.model_validate(r) for r in self.db.execute(stmt)]

    def summary(self, branch_id: uuid.UUID | None) -> HiveSummary:
        s = load_settings(self.db)
        scope = self.actor.scope_branch(branch_id)
        counts = self.repo.status_counts(scope)
        overdue, weak, treated = self.repo.attention_counts(
            self.today, scope, s.inspection_interval_days, s.weak_strength
        )
        return HiveSummary(
            total_live=sum(counts.get(st, 0) for st in LIVE_STATUSES),
            overdue=overdue,
            weak=weak,
            under_treatment=treated,
            by_status=[StatusCount(status=st, count=counts.get(st, 0)) for st in HiveStatus],
        )

    def qr_svg(self, hive_id: uuid.UUID) -> str:
        return generate_qr_svg(self._get(hive_id).qr_token)

    # --- commands --------------------------------------------------------------
    def create(self, data: HiveCreate) -> HiveOut:
        self._ensure_code_free(data.code)
        fields = data.model_dump(exclude={"branch_id", "installed_on"})
        hive = Hive(
            **fields,
            branch_id=self.actor.working_branch(self.db, data.branch_id),
            installed_on=data.installed_on or self.today,
            qr_token=new_qr_token(),
        )
        if hive.installed_on > self.today:
            raise RuleViolationError("O'rnatilgan sana kelajakda bo'lmasligi kerak", code="date_in_future")
        self.db.add(hive)
        self.db.flush()
        audit.record(self.db, self.actor, "hive.created", "hive", hive.id, {"code": hive.code})
        return self.get(hive.id)

    def update(self, hive_id: uuid.UUID, data: HiveUpdate) -> HiveOut:
        hive = self._get(hive_id)
        fields = data.model_dump(exclude_unset=True)
        for required in (
            "code",
            "hive_type",
            "breed",
            "frames",
            "supers",
            "strength",
            "temper",
            "origin",
            "notes",
        ):
            if fields.get(required, "") is None:
                del fields[required]
        if "code" in fields and fields["code"] != hive.code:
            self._ensure_code_free(fields["code"])
        if fields.get("branch_id") is not None:
            fields["branch_id"] = self.actor.working_branch(self.db, fields["branch_id"])
        elif "branch_id" in fields:
            del fields["branch_id"]
        for key, value in fields.items():
            setattr(hive, key, value)
        changes = audit.diff(hive)
        if changes:
            audit.record(self.db, self.actor, "hive.updated", "hive", hive.id, changes)
        self.db.flush()
        return self.get(hive.id)

    def change_status(self, hive_id: uuid.UUID, data: StatusChange) -> HiveOut:
        hive = self.repo.lock(hive_id)
        if hive is None:
            raise NotFoundError("Uya topilmadi")
        self.actor.ensure_branch(hive.branch_id)
        if hive.status == data.status:
            raise RuleViolationError("Holat o'zgarmadi", code="no_change")
        on = data.on or self.today
        if on > self.today:
            raise RuleViolationError("Sana kelajakda bo'lmasligi kerak", code="date_in_future")
        old = hive.status
        hive.status = data.status
        hive.closed_on = None if data.status in LIVE_STATUSES else on
        audit.record(
            self.db, self.actor, "hive.status_changed", "hive", hive.id,
            {"status": [old, data.status], "on": on, "note": data.note},
        )  # fmt: skip
        self.db.flush()
        return self.get(hive.id)

    def archive(self, hive_id: uuid.UUID) -> None:
        """Hide a record entered by mistake. History (inspections, harvests) stays."""
        hive = self._get(hive_id)
        hive.archived_at = clock.utcnow()
        hive.code = f"{hive.code[:11]}~{secrets.token_hex(4)}"  # frees the painted number for reuse
        audit.record(self.db, self.actor, "hive.archived", "hive", hive.id)

    def rotate_qr(self, hive_id: uuid.UUID) -> None:
        hive = self._get(hive_id)
        hive.qr_token = new_qr_token()
        audit.record(self.db, self.actor, "hive.qr_rotated", "hive", hive.id)

    # --- internals -------------------------------------------------------------
    def _get(self, hive_id: uuid.UUID) -> Hive:
        hive = self.repo.get(hive_id)
        if hive is None:
            raise NotFoundError("Uya topilmadi")
        self.actor.ensure_branch(hive.branch_id)
        return hive

    def _ensure_code_free(self, code: str) -> None:
        if self.repo.by_code(code) is not None:
            raise ConflictError("Bu raqamli uya mavjud", code="hive_code_taken")

    def _out(self, row: Any, interval_days: int, weak_strength: int) -> HiveOut:
        h: Hive = row.Hive
        live = h.status in LIVE_STATUSES
        reference = h.last_inspected_on or h.installed_on
        days = (self.today - h.last_inspected_on).days if h.last_inspected_on else None
        return HiveOut(
            **{
                c: getattr(h, c)
                for c in HiveOut.model_fields
                if c
                not in {"branch_name", "days_since_inspection", "is_overdue", "is_weak", "withdrawal_until"}
            },
            branch_name=row.branch_name,
            days_since_inspection=days,
            is_overdue=live and (self.today - reference).days > interval_days,
            is_weak=live and h.strength <= weak_strength,
            withdrawal_until=row.withdrawal_until,
        )
