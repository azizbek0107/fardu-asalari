"""Imports every model module so Base.metadata is complete (Alembic, tests)."""

from app.modules.audit import models as audit
from app.modules.auth import models as auth
from app.modules.branches import models as branches
from app.modules.customers import models as customers
from app.modules.employees import models as employees
from app.modules.expenses import models as expenses
from app.modules.harvests import models as harvests
from app.modules.hives import models as hives
from app.modules.inspections import models as inspections
from app.modules.inventory import models as inventory
from app.modules.notifications import models as notifications
from app.modules.payments import models as payments
from app.modules.products import models as products
from app.modules.sales import models as sales
from app.modules.settings import models as settings
from app.modules.users import models as users

__all__ = [
    "audit",
    "auth",
    "branches",
    "customers",
    "employees",
    "expenses",
    "harvests",
    "hives",
    "inspections",
    "inventory",
    "notifications",
    "payments",
    "products",
    "sales",
    "settings",
    "users",
]
