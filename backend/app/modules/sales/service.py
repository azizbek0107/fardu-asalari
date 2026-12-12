import uuid
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.actor import Actor
from app.core.exceptions import NotFoundError, RuleViolationError
from app.core.permissions import P
from app.modules.audit import service as audit
from app.modules.customers.models import Customer, CustomerKind, CustomerStatus
from app.modules.customers.repository import CustomerRepository
from app.modules.payments.ledger import Ledger
from app.modules.products import stock
from app.modules.products.models import MovementType, Product
from app.modules.sales.models import Sale, SaleItem, SaleStatus
from app.modules.sales.schemas import CancelIn, SaleCreate, SaleOut
from app.modules.settings.service import load_settings
from app.shared import clock, idempotency
from app.shared.pagination import PageParams, paginate

CENT = Decimal("0.01")
BACKDATE_LIMIT = timedelta(days=31)


class SaleService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor
        self.today = clock.today()

    @staticmethod
    def _full() -> tuple[Any, ...]:
        return (
            joinedload(Sale.customer),
            joinedload(Sale.seller),
            selectinload(Sale.items).joinedload(SaleItem.product),
        )

    # --- queries ---------------------------------------------------------------
    def page(
        self,
        paging: PageParams,
        *,
        customer_id: uuid.UUID | None,
        branch_id: uuid.UUID | None,
        product_id: uuid.UUID | None,
        status: SaleStatus | None,
        has_debt: bool,
        date_from: date | None,
        date_to: date | None,
        search: str | None,
    ) -> dict[str, Any]:
        stmt = select(Sale).options(*self._full()).order_by(Sale.sold_on.desc(), Sale.sale_no.desc())
        branch = self.actor.scope_branch(branch_id)
        for column, value in (
            (Sale.customer_id, customer_id),
            (Sale.branch_id, branch),
            (Sale.status, status),
        ):
            if value is not None:
                stmt = stmt.where(column == value)
        if product_id is not None:
            stmt = stmt.where(Sale.id.in_(select(SaleItem.sale_id).where(SaleItem.product_id == product_id)))
        if has_debt:
            stmt = stmt.where(Sale.status != SaleStatus.CANCELLED, Sale.paid_amount < Sale.total)
        if date_from:
            stmt = stmt.where(Sale.sold_on >= date_from)
        if date_to:
            stmt = stmt.where(Sale.sold_on <= date_to)
        if search:
            conditions: list[ColumnElement[bool]] = [
                Sale.customer_id.in_(
                    select(Customer.id).where(
                        Customer.full_name.icontains(search, autoescape=True)
                        | Customer.phone.icontains(search, autoescape=True)
                        | Customer.code.icontains(search, autoescape=True)
                    )
                )
            ]
            if search.isdecimal() and len(search) < 10:
                conditions.append(Sale.sale_no == int(search))
            stmt = stmt.where(or_(*conditions))
        result = paginate(self.db, stmt, paging)
        result["items"] = [SaleOut.build(s) for s in result["items"]]
        return result

    def get(self, sale_id: uuid.UUID) -> SaleOut:
        sale = self.db.scalar(
            select(Sale)
            .where(Sale.id == sale_id)
            .options(*self._full())
            .execution_options(populate_existing=True)
        )
        if sale is None:
            raise NotFoundError("Sotuv topilmadi")
        self.actor.ensure_branch(sale.branch_id)
        return SaleOut.build(sale)

    # --- commands --------------------------------------------------------------
    def create(self, data: SaleCreate, key: str) -> SaleOut:
        request_hash = idempotency.fingerprint("sale.create", self.actor, data)
        idempotency.claim(self.db, key)
        existing = self.db.scalar(select(Sale).where(Sale.idempotency_key == key))
        if existing is not None:
            idempotency.ensure_same_request(existing.request_hash, request_hash)
            return self.get(existing.id)

        sold_on = data.sold_on or self.today
        if sold_on > self.today or sold_on < self.today - BACKDATE_LIMIT:
            raise RuleViolationError("Sotuv sanasi noto'g'ri", code="date_invalid")
        customer = None
        if data.customer_id is not None:
            customer = CustomerRepository(self.db).get(data.customer_id)
            if customer is None:
                raise NotFoundError("Mijoz topilmadi")
        branch_id = self.actor.working_branch(self.db, data.branch_id)

        # Lock products in a stable order so two simultaneous sales never deadlock.
        products: dict[uuid.UUID, Product] = {
            pid: stock.lock_product(self.db, pid) for pid in sorted({line.product_id for line in data.items})
        }
        lines: list[SaleItem] = []
        cut_price = False
        for position, line in enumerate(data.items, start=1):
            product = products[line.product_id]
            if not product.is_active:
                raise RuleViolationError(f"{product.name} sotuvda emas", code="product_inactive")
            list_price = self._list_price(product, customer)
            price = line.unit_price if line.unit_price is not None else list_price
            cut_price = cut_price or price < list_price
            lines.append(
                SaleItem(
                    position=position,
                    product_id=product.id,
                    quantity=line.quantity,
                    unit_price=price,
                    line_total=(price * line.quantity).quantize(CENT, ROUND_HALF_UP),
                )
            )
        if (cut_price or data.discount > 0) and not self.actor.can(P.SALES_DISCOUNT):
            raise RuleViolationError("Chegirma berishga ruxsatingiz yo'q", code="discount_forbidden")
        subtotal = sum((i.line_total for i in lines), Decimal(0))
        if data.discount > subtotal:
            raise RuleViolationError("Chegirma summadan katta", code="discount_too_big")
        total = subtotal - data.discount
        paying = data.payment.amount if data.payment else Decimal(0)
        if paying > total:
            raise RuleViolationError(
                "To'lov summadan katta", code="overpayment", details={"total": str(total)}
            )
        if paying < total:
            self._check_credit(customer)

        sale = Sale(
            branch_id=branch_id,
            customer_id=customer.id if customer else None,
            sold_on=sold_on,
            subtotal=subtotal,
            discount=data.discount,
            total=total,
            paid_amount=Decimal(0),
            note=data.note,
            sold_by=self.actor.user_id,
            idempotency_key=key,
            request_hash=request_hash,
            items=lines,
        )
        self.db.add(sale)
        self.db.flush()
        for item in lines:
            stock.move(
                self.db, self.actor, products[item.product_id], MovementType.SALE, -item.quantity,
                sale_id=sale.id, note=f"Sotuv #{sale.sale_no}",
            )  # fmt: skip
        if data.payment is not None:
            Ledger(self.db, self.actor).pay_sale(sale, data.payment.method_id, data.payment.amount, branch_id)
        audit.record(
            self.db, self.actor, "sale.created", "sale", sale.id,
            {"sale_no": sale.sale_no, "total": total, "discount": data.discount, "customer_id": sale.customer_id},
        )  # fmt: skip
        self.db.flush()
        return self.get(sale.id)

    def cancel(self, sale_id: uuid.UUID, data: CancelIn) -> SaleOut:
        """Returns the goods to stock. Money must be refunded first, through payments."""
        sale = self.db.scalar(
            select(Sale)
            .where(Sale.id == sale_id)
            .options(selectinload(Sale.items))
            .with_for_update(of=Sale)
            .execution_options(populate_existing=True)
        )
        if sale is None:
            raise NotFoundError("Sotuv topilmadi")
        self.actor.ensure_branch(sale.branch_id)
        if sale.status == SaleStatus.CANCELLED:
            raise RuleViolationError("Sotuv allaqachon bekor qilingan", code="already_cancelled")
        if sale.paid_amount > 0:
            raise RuleViolationError(
                "Avval to'lovni qaytaring", code="sale_has_payments", details={"paid": str(sale.paid_amount)}
            )
        for item in sorted(sale.items, key=lambda i: i.product_id):
            product = stock.lock_product(self.db, item.product_id)
            stock.move(
                self.db, self.actor, product, MovementType.SALE_CANCEL, item.quantity,
                sale_id=sale.id, note=data.reason,
            )  # fmt: skip
        sale.status = SaleStatus.CANCELLED
        sale.cancelled_at = clock.utcnow()
        sale.cancel_reason = data.reason
        audit.record(self.db, self.actor, "sale.cancelled", "sale", sale.id, {"reason": data.reason})
        self.db.flush()
        return self.get(sale.id)

    # --- internals -------------------------------------------------------------
    @staticmethod
    def _list_price(product: Product, customer: Customer | None) -> Decimal:
        wholesale = customer is not None and customer.kind != CustomerKind.RETAIL
        if wholesale and product.wholesale_price is not None:
            return product.wholesale_price
        return product.price

    def _check_credit(self, customer: Customer | None) -> None:
        if customer is None:
            raise RuleViolationError("Nasiyaga sotish uchun mijozni tanlang", code="credit_needs_customer")
        if not load_settings(self.db).allow_sale_on_credit:
            raise RuleViolationError("Nasiyaga sotish o'chirilgan", code="credit_disabled")
        if customer.status == CustomerStatus.BLOCKED:
            raise RuleViolationError("Bu mijozga nasiya berilmaydi", code="customer_blocked")
