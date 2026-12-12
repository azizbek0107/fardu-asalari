import uuid
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.actor import Actor
from app.core.exceptions import NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.hives.models import LIVE_STATUSES, Hive, HiveStatus
from app.modules.hives.repository import HiveRepository
from app.modules.inspections.models import Disease, Inspection, Treatment
from app.modules.inspections.schemas import (
    InspectionCreate,
    InspectionOut,
    TreatmentCreate,
    TreatmentOut,
    VoidIn,
)
from app.modules.notifications.models import NotificationType, Severity
from app.modules.notifications.notify import notify
from app.modules.settings.service import load_settings
from app.shared import clock
from app.shared.pagination import PageParams, paginate

# Diseases a beekeeper must not ignore: announced to the whole team at once.
NOTIFIABLE = {Disease.AMERICAN_FOULBROOD, Disease.EUROPEAN_FOULBROOD, Disease.NOSEMA}


class InspectionService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.today = clock.today()

    # --- inspections -----------------------------------------------------------
    def page(
        self,
        paging: PageParams,
        *,
        hive_id: uuid.UUID | None,
        branch_id: uuid.UUID | None,
        disease: Disease | None,
        date_from: date | None,
        date_to: date | None,
        include_voided: bool,
    ) -> dict[str, Any]:
        stmt = (
            select(Inspection)
            .options(joinedload(Inspection.hive), joinedload(Inspection.inspector))
            .order_by(Inspection.inspected_on.desc(), Inspection.created_at.desc(), Inspection.id)
        )
        branch = self.actor.scope_branch(branch_id)
        for column, value in (
            (Inspection.hive_id, hive_id),
            (Inspection.branch_id, branch),
            (Inspection.disease, disease),
        ):
            if value is not None:
                stmt = stmt.where(column == value)
        if date_from:
            stmt = stmt.where(Inspection.inspected_on >= date_from)
        if date_to:
            stmt = stmt.where(Inspection.inspected_on <= date_to)
        if not include_voided:
            stmt = stmt.where(Inspection.voided_at.is_(None))
        result = paginate(self.db, stmt, paging)
        result["items"] = [self._inspection_out(i) for i in result["items"]]
        return result

    def create(self, data: InspectionCreate) -> InspectionOut:
        hive = self._lock_live_hive(data.hive_id)
        on = data.inspected_on or self.today
        self._check_date(on, hive)
        inspection = Inspection(
            **data.model_dump(exclude={"hive_id", "inspected_on", "set_status"}),
            hive_id=hive.id,
            branch_id=hive.branch_id,
            inspected_on=on,
            inspector_id=self.actor.user_id,
        )
        self.db.add(inspection)
        # A back-dated inspection must not overwrite a newer picture of the colony.
        if hive.last_inspected_on is None or on >= hive.last_inspected_on:
            hive.last_inspected_on = on
            hive.strength = data.strength
            hive.temper = data.temper
        if data.set_status is not None and data.set_status != hive.status:
            if data.set_status not in LIVE_STATUSES:
                raise RuleViolationError(
                    "Ko'rikda faqat 'faol' yoki 'onasiz' holati belgilanadi", code="status_invalid"
                )
            audit.record(
                self.db, self.actor, "hive.status_changed", "hive", hive.id,
                {"status": [hive.status, data.set_status], "on": on, "note": "ko'rik"},
            )  # fmt: skip
            hive.status = data.set_status
        self.db.flush()
        if data.disease in NOTIFIABLE:
            notify(
                self.db,
                NotificationType.DISEASE,
                "Xavfli kasallik belgisi",
                f"Uya {hive.code}: {data.disease.value}",
                severity=Severity.CRITICAL,
                branch_id=hive.branch_id,
                hive_id=hive.id,
                dedupe_key=f"disease:{hive.id}:{data.disease}:{on}",
            )
        if hive.status == HiveStatus.QUEENLESS:
            notify(
                self.db,
                NotificationType.QUEENLESS,
                "Ona arisiz oila",
                f"Uya {hive.code}: ona ari va tuxum ko'rinmadi",
                severity=Severity.WARNING,
                branch_id=hive.branch_id,
                hive_id=hive.id,
                dedupe_key=f"queenless:{hive.id}:{on}",
            )
        audit.record(
            self.db, self.actor, "inspection.created", "inspection", inspection.id, {"hive": hive.code}
        )
        return self._get_inspection(inspection.id)

    def void(self, inspection_id: uuid.UUID, data: VoidIn) -> InspectionOut:
        inspection = self._get_inspection_row(inspection_id)
        if inspection.voided_at is not None:
            raise RuleViolationError("Yozuv allaqachon bekor qilingan", code="already_voided")
        inspection.voided_at = clock.utcnow()
        inspection.void_reason = data.reason
        self.db.flush()
        self._refresh_last_inspection(inspection.hive_id)
        audit.record(
            self.db, self.actor, "inspection.voided", "inspection", inspection.id, {"reason": data.reason}
        )
        return self._get_inspection(inspection.id)

    # --- treatments ------------------------------------------------------------
    def treatments(
        self,
        paging: PageParams,
        *,
        hive_id: uuid.UUID | None,
        branch_id: uuid.UUID | None,
        active_only: bool,
    ) -> dict[str, Any]:
        stmt = (
            select(Treatment)
            .options(joinedload(Treatment.hive), joinedload(Treatment.author))
            .where(Treatment.voided_at.is_(None))
            .order_by(Treatment.treated_on.desc(), Treatment.created_at.desc(), Treatment.id)
        )
        branch = self.actor.scope_branch(branch_id)
        if hive_id is not None:
            stmt = stmt.where(Treatment.hive_id == hive_id)
        if branch is not None:
            stmt = stmt.where(Treatment.branch_id == branch)
        if active_only:
            stmt = stmt.where(Treatment.withdrawal_until >= self.today)
        result = paginate(self.db, stmt, paging)
        result["items"] = [self._treatment_out(t) for t in result["items"]]
        return result

    def treat(self, data: TreatmentCreate) -> list[TreatmentOut]:
        on = data.treated_on or self.today
        if on > self.today:
            raise RuleViolationError("Sana kelajakda bo'lmasligi kerak", code="date_in_future")
        days = data.withdrawal_days
        if days is None:
            days = load_settings(self.db).default_withdrawal_days
        created: list[Treatment] = []
        for hive_id in sorted(set(data.hive_ids)):  # stable lock order
            hive = self._lock_live_hive(hive_id)
            treatment = Treatment(
                hive_id=hive.id,
                branch_id=hive.branch_id,
                treated_on=on,
                disease=data.disease,
                medicine=data.medicine,
                dose=data.dose,
                withdrawal_until=on + timedelta(days=days),
                notes=data.notes,
                created_by=self.actor.user_id,
            )
            self.db.add(treatment)
            created.append(treatment)
        self.db.flush()
        audit.record(
            self.db, self.actor, "treatment.created", "treatment", created[0].id,
            {"hives": len(created), "medicine": data.medicine, "withdrawal_days": days},
        )  # fmt: skip
        return [self._get_treatment(t.id) for t in created]

    def void_treatment(self, treatment_id: uuid.UUID, data: VoidIn) -> TreatmentOut:
        treatment = self.db.get(Treatment, treatment_id)
        if treatment is None:
            raise NotFoundError("Davolash yozuvi topilmadi")
        self.actor.ensure_branch(treatment.branch_id)
        if treatment.voided_at is not None:
            raise RuleViolationError("Yozuv allaqachon bekor qilingan", code="already_voided")
        treatment.voided_at = clock.utcnow()
        treatment.void_reason = data.reason
        audit.record(
            self.db, self.actor, "treatment.voided", "treatment", treatment.id, {"reason": data.reason}
        )
        self.db.flush()
        return self._get_treatment(treatment.id)

    # --- internals -------------------------------------------------------------
    def _lock_live_hive(self, hive_id: uuid.UUID) -> Hive:
        hive = HiveRepository(self.db).lock(hive_id)
        if hive is None:
            raise NotFoundError("Uya topilmadi")
        self.actor.ensure_branch(hive.branch_id)
        if hive.status not in LIVE_STATUSES:
            raise RuleViolationError(f"Uya {hive.code} faol emas", code="hive_closed")
        return hive

    def _check_date(self, on: date, hive: Hive) -> None:
        if on > self.today:
            raise RuleViolationError("Sana kelajakda bo'lmasligi kerak", code="date_in_future")
        if on < hive.installed_on:
            raise RuleViolationError("Sana uya o'rnatilgan kundan oldin", code="date_before_install")

    def _refresh_last_inspection(self, hive_id: uuid.UUID) -> None:
        hive = HiveRepository(self.db).lock(hive_id)
        if hive is None:
            return
        latest = self.db.scalar(
            select(Inspection)
            .where(Inspection.hive_id == hive_id, Inspection.voided_at.is_(None))
            .order_by(Inspection.inspected_on.desc(), Inspection.created_at.desc())
            .limit(1)
        )
        hive.last_inspected_on = latest.inspected_on if latest else None
        if latest is not None:
            hive.strength = latest.strength
            hive.temper = latest.temper

    def _get_inspection_row(self, inspection_id: uuid.UUID) -> Inspection:
        inspection = self.db.scalar(
            select(Inspection)
            .where(Inspection.id == inspection_id)
            .options(joinedload(Inspection.hive), joinedload(Inspection.inspector))
            .execution_options(populate_existing=True)
        )
        if inspection is None:
            raise NotFoundError("Ko'rik topilmadi")
        self.actor.ensure_branch(inspection.branch_id)
        return inspection

    def _get_inspection(self, inspection_id: uuid.UUID) -> InspectionOut:
        return self._inspection_out(self._get_inspection_row(inspection_id))

    def _get_treatment(self, treatment_id: uuid.UUID) -> TreatmentOut:
        treatment = self.db.scalar(
            select(Treatment)
            .where(Treatment.id == treatment_id)
            .options(joinedload(Treatment.hive), joinedload(Treatment.author))
            .execution_options(populate_existing=True)
        )
        if treatment is None:
            raise NotFoundError("Davolash yozuvi topilmadi")
        return self._treatment_out(treatment)

    @staticmethod
    def _inspection_out(i: Inspection) -> InspectionOut:
        return InspectionOut(
            **{
                c: getattr(i, c)
                for c in InspectionOut.model_fields
                if c not in {"hive_code", "inspector_name"}
            },
            hive_code=i.hive.code,
            inspector_name=i.inspector.full_name if i.inspector else None,
        )

    def _treatment_out(self, t: Treatment) -> TreatmentOut:
        return TreatmentOut(
            **{
                c: getattr(t, c)
                for c in TreatmentOut.model_fields
                if c not in {"hive_code", "author_name", "is_active"}
            },
            hive_code=t.hive.code,
            author_name=t.author.full_name if t.author else None,
            is_active=t.voided_at is None and t.withdrawal_until >= self.today,
        )
