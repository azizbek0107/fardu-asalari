import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import and_, func, literal, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import NotFoundError
from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository
from app.modules.customers.schemas import CustomerOut, CustomerSort
from app.modules.customers.service import CustomerService
from app.modules.hives.models import LIVE_STATUSES, Hive
from app.modules.hives.repository import overdue_condition
from app.modules.inspections.models import Treatment
from app.modules.notifications.models import (
    CustomerReminder,
    Notification,
    NotificationRead,
    NotificationType,
    Severity,
)
from app.modules.notifications.notify import notify
from app.modules.notifications.schemas import ReminderOut
from app.modules.sales.models import Sale, SaleStatus
from app.modules.settings.service import load_settings
from app.shared import clock
from app.shared.pagination import PageParams, paginate

WITHDRAWAL_LOOKBACK = timedelta(days=3)


class NotificationService:
    def __init__(self, db: Session, actor: Actor) -> None:
        self.db = db
        self.actor = actor

    def page(self, paging: PageParams, *, unread_only: bool) -> dict[str, Any]:
        is_read = NotificationRead.user_id.is_not(None).label("is_read")
        stmt = (
            select(
                Notification.id,
                Notification.type,
                Notification.severity,
                Notification.title,
                Notification.body,
                Notification.hive_id,
                Notification.customer_id,
                Notification.created_at,
                is_read,
            )
            .outerjoin(NotificationRead, self._mine())
            .where(self._visible())
            .order_by(Notification.created_at.desc(), Notification.id)
        )
        if unread_only:
            stmt = stmt.where(NotificationRead.user_id.is_(None))
        return paginate(self.db, stmt, paging, scalars=False)

    def unread(self) -> int:
        return (
            self.db.scalar(
                select(func.count(Notification.id))
                .outerjoin(NotificationRead, self._mine())
                .where(self._visible(), NotificationRead.user_id.is_(None))
            )
            or 0
        )

    def mark_read(self, notification_id: uuid.UUID | None) -> None:
        stmt = select(Notification.id, literal(self.actor.user_id), func.now()).where(self._visible())
        if notification_id is not None:
            stmt = stmt.where(Notification.id == notification_id)
        self.db.execute(
            insert(NotificationRead)
            .from_select(["notification_id", "user_id", "read_at"], stmt)
            .on_conflict_do_nothing()
        )

    def reminders(self, paging: PageParams) -> dict[str, Any]:
        """Customers who owe money, with a ready text. Sending itself happens outside the system."""
        result = CustomerService(self.db, self.actor).page(
            paging, search=None, kind=None, status=None, has_debt=True, sort=CustomerSort.DEBT
        )
        customers: list[CustomerOut] = result["items"]
        last = self._last_reminders([c.id for c in customers])
        farm = load_settings(self.db)
        result["items"] = [
            ReminderOut(
                customer=c,
                suggested_message=_message(c, farm.farm_name, farm.currency),
                last_reminded_at=last.get(c.id),
            )
            for c in customers
        ]
        return result

    def log_reminder(self, customer_id: uuid.UUID, message: str) -> None:
        if CustomerRepository(self.db).get(customer_id) is None:
            raise NotFoundError("Mijoz topilmadi")
        self.db.add(CustomerReminder(customer_id=customer_id, message=message, sent_by=self.actor.user_id))

    def _last_reminders(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, datetime]:
        rows = self.db.execute(
            select(CustomerReminder.customer_id, func.max(CustomerReminder.created_at))
            .where(CustomerReminder.customer_id.in_(ids))
            .group_by(CustomerReminder.customer_id)
        )
        return {customer_id: at for customer_id, at in rows}

    def _mine(self) -> Any:
        return and_(
            NotificationRead.notification_id == Notification.id,
            NotificationRead.user_id == self.actor.user_id,
        )

    def _visible(self) -> Any:
        if self.actor.branch_id is None:
            return Notification.id.is_not(None)
        return or_(Notification.branch_id.is_(None), Notification.branch_id == self.actor.branch_id)


def _message(c: CustomerOut, farm: str, currency: str) -> str:
    amount = f"{c.debt:,.0f}".replace(",", " ")
    return f"Assalomu alaykum, {c.full_name}! {farm}: asal xaridi bo'yicha qarzingiz {amount} {currency}."


def generate_notifications(db: Session) -> int:
    """Background job. Idempotent: each fact is announced once (dedupe_key)."""
    today = clock.today()
    settings = load_settings(db)
    created = 0
    live = (Hive.archived_at.is_(None), Hive.status.in_(LIVE_STATUSES))

    overdue = select(Hive).where(*live, overdue_condition(today, settings.inspection_interval_days))
    for hive in db.scalars(overdue):
        last = hive.last_inspected_on or hive.installed_on
        created += notify(
            db,
            NotificationType.INSPECTION_DUE,
            "Uya ko'rigi kechikdi",
            f"Uya {hive.code}: oxirgi ko'rik {last:%d.%m.%Y}",
            severity=Severity.WARNING,
            hive_id=hive.id,
            branch_id=hive.branch_id,
            dedupe_key=f"inspection_due:{hive.id}:{last}",
        )

    weak = select(Hive).where(
        *live, Hive.strength <= settings.weak_strength, Hive.last_inspected_on.is_not(None)
    )
    for hive in db.scalars(weak):
        created += notify(
            db,
            NotificationType.WEAK_COLONY,
            "Kuchsiz ari oilasi",
            f"Uya {hive.code}: kuchi {hive.strength}/10",
            severity=Severity.INFO,
            hive_id=hive.id,
            branch_id=hive.branch_id,
            dedupe_key=f"weak:{hive.id}:{hive.last_inspected_on}",
        )

    ended = (
        select(Treatment, Hive.code)
        .join(Hive, Hive.id == Treatment.hive_id)
        .where(
            Treatment.voided_at.is_(None),
            Treatment.withdrawal_until < today,
            Treatment.withdrawal_until >= today - WITHDRAWAL_LOOKBACK,
        )
    )
    for treatment, code in db.execute(ended):
        created += notify(
            db,
            NotificationType.WITHDRAWAL_ENDED,
            "Davolash muddati tugadi",
            f"Uya {code}: {treatment.medicine} — endi asal olish mumkin",
            hive_id=treatment.hive_id,
            branch_id=treatment.branch_id,
            dedupe_key=f"withdrawal:{treatment.id}",
        )

    debts = (
        select(Sale, Customer.full_name, Customer.code)
        .join(Customer, Customer.id == Sale.customer_id)
        .where(
            Customer.deleted_at.is_(None),
            Sale.status != SaleStatus.CANCELLED,
            Sale.paid_amount < Sale.total,
            Sale.sold_on <= today - timedelta(days=settings.debt_reminder_days),
        )
    )
    for sale, name, code in db.execute(debts):
        created += notify(
            db,
            NotificationType.DEBT,
            "Nasiya qarzi",
            f"{name} ({code}), sotuv #{sale.sale_no}: {sale.balance:,.0f} {settings.currency}".replace(
                ",", " "
            ),
            severity=Severity.WARNING,
            customer_id=sale.customer_id,
            branch_id=sale.branch_id,
            dedupe_key=f"debt:{sale.id}",
        )
    return created
