"""Reference data the system cannot work without. Contains no demo records. Safe to repeat."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import DEFAULT_ROLES, PERMISSION_LABELS, SUPER_ADMIN
from app.modules.branches.models import Branch
from app.modules.payments.models import MethodKind, PaymentMethod
from app.modules.settings.models import FarmSettings
from app.modules.users.models import Permission, Role

PAYMENT_METHODS = (
    ("CASH", "Naqd", MethodKind.CASH),
    ("CARD", "Karta", MethodKind.CARD),
    ("BANK_TRANSFER", "Bank o'tkazmasi", MethodKind.BANK_TRANSFER),
    ("CLICK", "Click", MethodKind.ONLINE),
    ("PAYME", "Payme", MethodKind.ONLINE),
    ("OTHER", "Boshqa", MethodKind.OTHER),
)


def seed(db: Session) -> None:
    permissions = {p.code: p for p in db.scalars(select(Permission))}
    for code, label in PERMISSION_LABELS.items():
        existing = permissions.get(code.value)
        if existing is None:
            permissions[code.value] = Permission(code=code.value, label=label)
            db.add(permissions[code.value])
        else:
            existing.label = label
    db.flush()

    roles = {r.code: r for r in db.scalars(select(Role))}
    for role_code, (name, defaults) in DEFAULT_ROLES.items():
        if role_code not in roles:
            db.add(
                Role(
                    code=role_code,
                    name=name,
                    is_system=True,
                    permissions=[permissions[p.value] for p in sorted(defaults)],
                )
            )
        elif role_code == SUPER_ADMIN:
            # Always complete, so newly introduced permissions reach the owner.
            roles[role_code].permissions = [
                permissions[c] for c in sorted(p.value for p in PERMISSION_LABELS)
            ]

    codes = set(db.scalars(select(PaymentMethod.code)))
    for code_, name, kind in PAYMENT_METHODS:
        if code_ not in codes:
            db.add(PaymentMethod(code=code_, name=name, kind=kind))
    if db.scalar(select(FarmSettings.id)) is None:
        db.add(FarmSettings())
    if db.scalar(select(Branch.id).limit(1)) is None:
        db.add(Branch(name="Asosiy paseka"))
    db.flush()
