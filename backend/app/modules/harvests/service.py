import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.actor import Actor
from app.core.exceptions import NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.branches.models import Branch
from app.modules.harvests.models import Harvest
from app.modules.harvests.schemas import HarvestCreate, HarvestOut, HarvestTotals, HiveTotal, ProductTotal
from app.modules.hives.models import Hive
from app.modules.hives.repository import HiveRepository
from app.modules.inspections.models import Treatment
from app.modules.inspections.schemas import VoidIn
from app.modules.products import stock
from app.modules.products.models import MovementType, Product
from app.shared import clock
from app.shared.pagination import PageParams, paginate

TOP_HIVES = 10


class HarvestService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.today = clock.today()

    def _base(self) -> Any:
        return (
            select(Harvest, Branch.name.label("branch_name"))
            .join(Branch, Branch.id == Harvest.branch_id)
            .options(joinedload(Harvest.hive), joinedload(Harvest.product), joinedload(Harvest.author))
        )

    def page(
        self,
        paging: PageParams,
        *,
        branch_id: uuid.UUID | None,
        hive_id: uuid.UUID | None,
        product_id: uuid.UUID | None,
        date_from: date | None,
        date_to: date | None,
        include_voided: bool,
    ) -> dict[str, Any]:
        stmt = self._filtered(
            self._base(), self.actor.scope_branch(branch_id), hive_id, product_id, date_from, date_to
        ).order_by(Harvest.harvested_on.desc(), Harvest.created_at.desc(), Harvest.id)
        if not include_voided:
            stmt = stmt.where(Harvest.voided_at.is_(None))
        result = paginate(self.db, stmt, paging, scalars=False)
        result["items"] = [self._out(r.Harvest, r.branch_name) for r in result["items"]]
        return result

    def totals(self, *, branch_id: uuid.UUID | None, date_from: date, date_to: date) -> HarvestTotals:
        if date_to < date_from:
            raise RuleViolationError("Sana oralig'i noto'g'ri", code="range_invalid")
        branch = self.actor.scope_branch(branch_id)
        by_product = self._filtered(
            select(
                Product.id.label("product_id"),
                Product.name.label("product_name"),
                Product.unit,
                func.sum(Harvest.quantity).label("quantity"),
                func.count(Harvest.id).label("count"),
            ).join(Product, Product.id == Harvest.product_id),
            branch, None, None, date_from, date_to,
        ).where(Harvest.voided_at.is_(None)).group_by(Product.id).order_by(func.sum(Harvest.quantity).desc())  # fmt: skip
        top = self._filtered(
            select(Hive.id.label("hive_id"), Hive.code.label("hive_code"), func.sum(Harvest.quantity).label("quantity"))
            .join(Hive, Hive.id == Harvest.hive_id)
            .join(Product, Product.id == Harvest.product_id),
            branch, None, None, date_from, date_to,
        ).where(Harvest.voided_at.is_(None), Product.category == "HONEY").group_by(Hive.id).order_by(
            func.sum(Harvest.quantity).desc()
        ).limit(TOP_HIVES)  # fmt: skip
        return HarvestTotals(
            date_from=date_from,
            date_to=date_to,
            by_product=[ProductTotal.model_validate(r) for r in self.db.execute(by_product)],
            top_hives=[HiveTotal.model_validate(r) for r in self.db.execute(top)],
        )

    def create(self, data: HarvestCreate) -> HarvestOut:
        on = data.harvested_on or self.today
        if on > self.today:
            raise RuleViolationError("Sana kelajakda bo'lmasligi kerak", code="date_in_future")
        hive = None
        if data.hive_id is not None:
            hive = HiveRepository(self.db).get(data.hive_id)
            if hive is None:
                raise NotFoundError("Uya topilmadi")
            self.actor.ensure_branch(hive.branch_id)
            if data.branch_id is not None and data.branch_id != hive.branch_id:
                raise RuleViolationError("Uya boshqa pasekada", code="branch_mismatch")
            branch_id = hive.branch_id
        else:
            branch_id = self.actor.working_branch(self.db, data.branch_id)
        product = stock.lock_product(self.db, data.product_id)
        if not product.is_active:
            raise RuleViolationError("Mahsulot faol emas", code="product_inactive")
        self._check_withdrawal(branch_id, hive, on)
        harvest = Harvest(
            **data.model_dump(exclude={"branch_id", "harvested_on", "hive_id"}),
            branch_id=branch_id,
            hive_id=hive.id if hive else None,
            harvested_on=on,
            created_by=self.actor.user_id,
        )
        self.db.add(harvest)
        self.db.flush()
        stock.move(self.db, self.actor, product, MovementType.HARVEST, data.quantity, harvest_id=harvest.id)
        audit.record(
            self.db, self.actor, "harvest.created", "harvest", harvest.id,
            {"product": product.name, "quantity": data.quantity, "hive": hive.code if hive else None},
        )  # fmt: skip
        self.db.flush()
        return self.get(harvest.id)

    def void(self, harvest_id: uuid.UUID, data: VoidIn) -> HarvestOut:
        """Takes the quantity back out of stock; refused when it was already sold."""
        harvest = self.db.scalar(select(Harvest).where(Harvest.id == harvest_id).with_for_update())
        if harvest is None:
            raise NotFoundError("Hosil yozuvi topilmadi")
        self.actor.ensure_branch(harvest.branch_id)
        if harvest.voided_at is not None:
            raise RuleViolationError("Yozuv allaqachon bekor qilingan", code="already_voided")
        product = stock.lock_product(self.db, harvest.product_id)
        stock.move(
            self.db, self.actor, product, MovementType.HARVEST_VOID, -harvest.quantity,
            harvest_id=harvest.id, note=data.reason,
        )  # fmt: skip
        harvest.voided_at = clock.utcnow()
        harvest.void_reason = data.reason
        audit.record(self.db, self.actor, "harvest.voided", "harvest", harvest.id, {"reason": data.reason})
        self.db.flush()
        return self.get(harvest.id)

    def get(self, harvest_id: uuid.UUID) -> HarvestOut:
        row = self.db.execute(
            self._base().where(Harvest.id == harvest_id).execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFoundError("Hosil yozuvi topilmadi")
        self.actor.ensure_branch(row.Harvest.branch_id)
        return self._out(row.Harvest, row.branch_name)

    # --- internals -------------------------------------------------------------
    def _check_withdrawal(self, branch_id: uuid.UUID, hive: Hive | None, on: date) -> None:
        """No honey from a colony whose medicine withdrawal period is still running."""
        stmt = select(Treatment).where(
            Treatment.voided_at.is_(None),
            Treatment.treated_on <= on,
            Treatment.withdrawal_until >= on,
        )
        stmt = (
            stmt.where(Treatment.hive_id == hive.id) if hive else stmt.where(Treatment.branch_id == branch_id)
        )
        blocking = self.db.scalars(stmt.options(joinedload(Treatment.hive)).limit(5)).all()
        if blocking:
            codes = ", ".join(sorted({t.hive.code for t in blocking}))
            until = max(t.withdrawal_until for t in blocking)
            raise RuleViolationError(
                f"Davolash muddati tugamagan ({codes}): {until:%d.%m.%Y} gacha asal olinmaydi",
                code="withdrawal_period",
                details={"hives": codes, "until": until.isoformat()},
            )

    @staticmethod
    def _filtered(
        stmt: Any,
        branch_id: uuid.UUID | None,
        hive_id: uuid.UUID | None,
        product_id: uuid.UUID | None,
        date_from: date | None,
        date_to: date | None,
    ) -> Any:
        for column, value in (
            (Harvest.branch_id, branch_id),
            (Harvest.hive_id, hive_id),
            (Harvest.product_id, product_id),
        ):
            if value is not None:
                stmt = stmt.where(column == value)
        if date_from:
            stmt = stmt.where(Harvest.harvested_on >= date_from)
        if date_to:
            stmt = stmt.where(Harvest.harvested_on <= date_to)
        return stmt

    @staticmethod
    def _out(h: Harvest, branch_name: str) -> HarvestOut:
        return HarvestOut(
            **{
                c: getattr(h, c)
                for c in HarvestOut.model_fields
                if c not in {"branch_name", "hive_code", "product_name", "unit", "author_name"}
            },
            branch_name=branch_name,
            hive_code=h.hive.code if h.hive else None,
            product_name=h.product.name,
            unit=h.product.unit,
            author_name=h.author.full_name if h.author else None,
        )
