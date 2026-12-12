import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.actor import Actor
from app.core.exceptions import NotFoundError, RuleViolationError
from app.modules.audit import service as audit
from app.modules.inventory.models import InventoryItem, InventoryTransaction, MovementType
from app.modules.inventory.schemas import ItemCreate, ItemOut, ItemUpdate, MovementIn, MovementOut
from app.modules.notifications.models import NotificationType, Severity
from app.modules.notifications.notify import notify
from app.shared import clock
from app.shared.pagination import PageParams, paginate


class InventoryService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def page(
        self,
        paging: PageParams,
        *,
        search: str | None,
        branch_id: uuid.UUID | None,
        low_only: bool,
        active_only: bool,
    ) -> dict[str, Any]:
        branch_id = self.actor.scope_branch(branch_id)
        stmt = select(InventoryItem).order_by(InventoryItem.name, InventoryItem.id)
        if search:
            stmt = stmt.where(
                or_(
                    InventoryItem.name.icontains(search, autoescape=True),
                    InventoryItem.sku.icontains(search, autoescape=True),
                )
            )
        if branch_id is not None:
            stmt = stmt.where(InventoryItem.branch_id == branch_id)
        if low_only:
            stmt = stmt.where(InventoryItem.quantity <= InventoryItem.min_quantity)
        if active_only:
            stmt = stmt.where(InventoryItem.is_active)
        result = paginate(self.db, stmt, paging)
        result["items"] = [self._out(i) for i in result["items"]]
        return result

    def create(self, data: ItemCreate) -> ItemOut:
        item = InventoryItem(
            **data.model_dump(exclude={"branch_id"}),
            branch_id=self.actor.working_branch(self.db, data.branch_id),
        )
        self.db.add(item)
        self.db.flush()
        audit.record(self.db, self.actor, "inventory.created", "inventory_item", item.id, {"name": item.name})
        return self._out(item)

    def update(self, item_id: uuid.UUID, data: ItemUpdate) -> ItemOut:
        item = self._get(item_id)
        for key, value in data.model_dump(exclude_unset=True).items():
            if value is not None or key == "sku":
                setattr(item, key, value)
        audit.record(self.db, self.actor, "inventory.updated", "inventory_item", item.id, audit.diff(item))
        self.db.flush()
        return self._out(item)

    def move(self, item_id: uuid.UUID, data: MovementIn) -> ItemOut:
        item = self.db.scalar(select(InventoryItem).where(InventoryItem.id == item_id).with_for_update())
        if item is None:
            raise NotFoundError("Mahsulot topilmadi")
        self.actor.ensure_branch(item.branch_id)
        match data.type:
            case MovementType.PURCHASE:
                delta = data.quantity
            case MovementType.ADJUSTMENT:
                delta = data.quantity - item.quantity
            case _:
                delta = -data.quantity
        if delta == 0:
            raise RuleViolationError("Qoldiq o'zgarmadi", code="no_change")
        after = item.quantity + delta
        if after < 0:
            raise RuleViolationError(
                "Omborda yetarli mahsulot yo'q", code="not_enough_stock", details={"left": str(item.quantity)}
            )
        item.quantity = after
        self.db.add(
            InventoryTransaction(
                item_id=item.id,
                type=data.type,
                delta=delta,
                quantity_after=after,
                unit_price=data.unit_price,
                note=data.note,
                created_by=self.actor.user_id,
            )
        )
        if delta < 0 and item.min_quantity > 0 and after <= item.min_quantity:
            notify(
                self.db,
                NotificationType.LOW_STOCK,
                "Mahsulot kam qoldi",
                f"{item.name}: {after.normalize():f} {item.unit}",
                severity=Severity.WARNING,
                branch_id=item.branch_id,
                dedupe_key=f"low_stock:{item.id}:{clock.today()}",
            )
        self.db.flush()
        return self._out(item)

    def movements(self, item_id: uuid.UUID, paging: PageParams) -> dict[str, Any]:
        self._get(item_id)
        stmt = (
            select(InventoryTransaction)
            .where(InventoryTransaction.item_id == item_id)
            .options(joinedload(InventoryTransaction.author))
            .order_by(InventoryTransaction.created_at.desc(), InventoryTransaction.id)
        )
        result = paginate(self.db, stmt, paging)
        result["items"] = [
            MovementOut(
                **{f: getattr(t, f) for f in MovementOut.model_fields if f != "author_name"},
                author_name=t.author.full_name if t.author else None,
            )
            for t in result["items"]
        ]
        return result

    def _get(self, item_id: uuid.UUID) -> InventoryItem:
        item = self.db.get(InventoryItem, item_id)
        if item is None:
            raise NotFoundError("Mahsulot topilmadi")
        self.actor.ensure_branch(item.branch_id)
        return item

    @staticmethod
    def _out(item: InventoryItem) -> ItemOut:
        out = ItemOut.model_validate(item)
        out.is_low = item.min_quantity > 0 and item.quantity <= item.min_quantity
        return out
