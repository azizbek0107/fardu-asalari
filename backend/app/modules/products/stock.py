"""The only place that changes Product.stock. Used by harvests, sales and manual adjustments."""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import NotFoundError, RuleViolationError
from app.modules.notifications.models import NotificationType, Severity
from app.modules.notifications.notify import notify
from app.modules.products.models import MovementType, Product, ProductMovement
from app.shared import clock


def lock_product(db: Session, product_id: uuid.UUID) -> Product:
    product = db.scalar(
        select(Product)
        .where(Product.id == product_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if product is None:
        raise NotFoundError("Mahsulot topilmadi")
    return product


def move(
    db: Session,
    actor: Actor | None,
    product: Product,
    type_: MovementType,
    delta: Decimal,
    *,
    harvest_id: uuid.UUID | None = None,
    sale_id: uuid.UUID | None = None,
    note: str = "",
) -> ProductMovement:
    """`product` must be locked by the caller."""
    if delta == 0:
        raise RuleViolationError("Qoldiq o'zgarmadi", code="no_change")
    after = product.stock + delta
    if after < 0:
        raise RuleViolationError(
            f"{product.name}: omborda yetarli emas",
            code="not_enough_stock",
            details={"product_id": str(product.id), "left": str(product.stock)},
        )
    product.stock = after
    movement = ProductMovement(
        product_id=product.id,
        type=type_,
        delta=delta,
        stock_after=after,
        harvest_id=harvest_id,
        sale_id=sale_id,
        note=note,
        created_by=actor.user_id if actor else None,
    )
    db.add(movement)
    if delta < 0 and product.min_stock > 0 and after <= product.min_stock:
        notify(
            db,
            NotificationType.LOW_STOCK,
            "Mahsulot kam qoldi",
            f"{product.name}: {after.normalize():f} {product.unit.value.lower()}",
            severity=Severity.WARNING,
            dedupe_key=f"low_product:{product.id}:{clock.today()}",
        )
    return movement
