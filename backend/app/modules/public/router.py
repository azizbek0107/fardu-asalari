"""Endpoints for the farm's public website: no login, nothing private.

GET  /public/info             farm contacts, products on sale (price, in stock or not), apiary count
POST /public/order-requests   "order honey" form; reaches staff as a notification
"""

import re
from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select

from app.api.dependencies import DB, ClientIp
from app.core.exceptions import TooManyRequestsError
from app.modules.auth.models import LoginAttempt
from app.modules.branches.models import Branch
from app.modules.hives.models import LIVE_STATUSES, Hive
from app.modules.notifications.models import NotificationType
from app.modules.notifications.notify import notify
from app.modules.products.models import Product
from app.modules.settings.models import FarmSettings
from app.shared import clock

router = APIRouter(prefix="/public", tags=["Public website"])

ORDER_LIMIT_PER_HOUR = 5  # per client address
ORDER_MESSAGE = "Buyurtmangiz qabul qilindi. Tez orada siz bilan bog'lanamiz."


class ProductOut(BaseModel):
    name: str
    category: str
    unit: str
    price: Decimal
    description: str
    in_stock: bool  # the exact quantity stays private


class InfoOut(BaseModel):
    farm_name: str
    phone: str | None
    address: str
    currency: str
    apiaries: int
    colonies: int
    products: list[ProductOut]


@router.get("/info")
def info(db: DB) -> InfoOut:
    farm = db.scalar(select(FarmSettings))
    products = db.scalars(
        select(Product).where(Product.is_active, Product.is_public).order_by(Product.category, Product.price)
    ).all()
    apiaries = db.scalar(select(func.count(Branch.id)).where(Branch.is_active)) or 0
    colonies = (
        db.scalar(
            select(func.count(Hive.id)).where(Hive.archived_at.is_(None), Hive.status.in_(LIVE_STATUSES))
        )
        or 0
    )
    return InfoOut(
        farm_name=farm.farm_name if farm else "AsalAri Pro",
        phone=farm.phone if farm else None,
        address=farm.address if farm else "",
        currency=farm.currency if farm else "UZS",
        apiaries=apiaries,
        colonies=colonies,
        products=[
            ProductOut(
                name=p.name,
                category=p.category.value,
                unit=p.unit.value,
                price=p.price,
                description=p.description,
                in_stock=p.stock > 0,
            )
            for p in products
        ],
    )


class OrderIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=7, max_length=25)
    product: str = Field(default="", max_length=100)
    quantity: str = Field(default="", max_length=40)
    comment: str = Field(default="", max_length=300)
    # Hidden on the page; people leave it empty, form-filling bots do not.
    website: str = Field(default="", max_length=200)

    @field_validator("name", "product", "quantity", "comment")
    @classmethod
    def strip(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("phone")
    @classmethod
    def uzbek_phone(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if len(digits) == 9:
            digits = "998" + digits
        if not re.fullmatch(r"998\d{9}", digits):
            raise ValueError("Telefon raqamini +998 XX XXX XX XX ko'rinishida kiriting")
        return f"+{digits[:3]} {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:]}"


class OrderOut(BaseModel):
    message: str


@router.post("/order-requests", status_code=status.HTTP_202_ACCEPTED)
def order_request(body: OrderIn, db: DB, ip: ClientIp) -> OrderOut:
    key = "public:order-request"
    since = clock.utcnow() - timedelta(hours=1)
    recent = db.scalar(
        select(func.count())
        .select_from(LoginAttempt)
        .where(LoginAttempt.username == key, LoginAttempt.ip == ip, LoginAttempt.created_at >= since)
    )
    if (recent or 0) >= ORDER_LIMIT_PER_HOUR:
        raise TooManyRequestsError("So'rovlar juda ko'p. Birozdan keyin qayta urinib ko'ring.")
    db.add(LoginAttempt(username=key, ip=ip, success=True))
    if body.website:
        return OrderOut(message=ORDER_MESSAGE)  # a bot: answer as usual, notify nobody
    lines = [f"Telefon: {body.phone}"]
    if body.product:
        lines.append(f"Mahsulot: {body.product}")
    if body.quantity:
        lines.append(f"Miqdor: {body.quantity}")
    if body.comment:
        lines.append(f"Izoh: {body.comment}")
    # One notification per phone per day, however often the form is sent.
    notify(
        db,
        NotificationType.ORDER_REQUEST,
        f"Saytdan buyurtma: {body.name}",
        "\n".join(lines),
        dedupe_key=f"order:{body.phone}:{clock.today().isoformat()}",
    )
    return OrderOut(message=ORDER_MESSAGE)
