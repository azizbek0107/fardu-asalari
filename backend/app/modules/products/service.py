import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, joinedload

from app.api.actor import Actor
from app.core.exceptions import ConflictError, NotFoundError
from app.modules.audit import service as audit
from app.modules.products import stock
from app.modules.products.models import MovementType, Product, ProductMovement
from app.modules.products.schemas import MovementOut, ProductIn, ProductOut, StockIn
from app.shared.pagination import PageParams, paginate


class ProductService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def find_all(self, *, active_only: bool) -> list[ProductOut]:
        stmt = select(Product).order_by(Product.category, Product.name)
        if active_only:
            stmt = stmt.where(Product.is_active)
        return [self.out(p) for p in self.db.scalars(stmt)]

    def get(self, product_id: uuid.UUID) -> ProductOut:
        return self.out(self._get(product_id))

    def create(self, data: ProductIn) -> ProductOut:
        self._ensure_name_free(data.name)
        product = Product(**data.model_dump(exclude={"stock"}))
        self.db.add(product)
        self.db.flush()
        audit.record(self.db, self.actor, "product.created", "product", product.id, data.model_dump())
        if data.stock:
            # The opening stock goes through the stock ledger, so the movement history starts with it.
            stock.move(
                self.db, self.actor, product, MovementType.ADJUSTMENT, data.stock, note="Boshlang'ich qoldiq"
            )
            self.db.flush()
            self.db.refresh(product)  # the stock as stored: NUMERIC(12,3)
        return self.out(product)

    def replace(self, product_id: uuid.UUID, data: ProductIn) -> ProductOut:
        """Prices of already made sales never change: sale lines keep their own price."""
        product = stock.lock_product(self.db, product_id)
        if data.name != product.name:
            self._ensure_name_free(data.name)
        for key, value in data.model_dump(exclude={"stock"}).items():
            setattr(product, key, value)
        changes = audit.diff(product)
        if changes:
            audit.record(self.db, self.actor, "product.updated", "product", product.id, changes)
        if data.stock is not None and data.stock != product.stock:
            stock.move(
                self.db, self.actor, product, MovementType.ADJUSTMENT, data.stock - product.stock,
                note="Mahsulot oynasida tuzatildi",
            )  # fmt: skip
        self.db.flush()
        self.db.refresh(product)
        return self.out(product)

    def remove(self, product_id: uuid.UUID) -> bool:
        """Delete an unused product; archive one with history. Returns True when deleted."""
        product = self._get(product_id)
        if self.db.scalar(select(exists().where(ProductMovement.product_id == product.id))):
            product.is_active = False
            audit.record(self.db, self.actor, "product.archived", "product", product.id)
            return False
        audit.record(self.db, self.actor, "product.deleted", "product", product.id, {"name": product.name})
        self.db.delete(product)
        return True

    def adjust(self, product_id: uuid.UUID, data: StockIn) -> ProductOut:
        product = stock.lock_product(self.db, product_id)
        delta = data.quantity - product.stock if data.type == MovementType.ADJUSTMENT else -data.quantity
        stock.move(self.db, self.actor, product, data.type, delta, note=data.note)
        audit.record(
            self.db, self.actor, "product.stock_adjusted", "product", product.id,
            {"type": data.type, "delta": delta, "note": data.note},
        )  # fmt: skip
        self.db.flush()
        return self.out(product)

    def movements(self, product_id: uuid.UUID, paging: PageParams) -> dict[str, Any]:
        self._get(product_id)
        stmt = (
            select(ProductMovement)
            .where(ProductMovement.product_id == product_id)
            .options(joinedload(ProductMovement.author))
            .order_by(ProductMovement.created_at.desc(), ProductMovement.id)
        )
        result = paginate(self.db, stmt, paging)
        result["items"] = [
            MovementOut(
                **{f: getattr(m, f) for f in MovementOut.model_fields if f != "author_name"},
                author_name=m.author.full_name if m.author else None,
            )
            for m in result["items"]
        ]
        return result

    def _get(self, product_id: uuid.UUID) -> Product:
        product = self.db.get(Product, product_id)
        if product is None:
            raise NotFoundError("Mahsulot topilmadi")
        return product

    def _ensure_name_free(self, name: str) -> None:
        if self.db.scalar(select(Product.id).where(Product.name == name)):
            raise ConflictError("Bu nomdagi mahsulot mavjud", code="product_exists")

    @staticmethod
    def out(product: Product) -> ProductOut:
        result = ProductOut.model_validate(product)
        result.is_low = product.min_stock > 0 and product.stock <= product.min_stock
        return result


def active_products(db: Session) -> Sequence[Product]:
    return db.scalars(select(Product).where(Product.is_active).order_by(Product.category, Product.name)).all()
