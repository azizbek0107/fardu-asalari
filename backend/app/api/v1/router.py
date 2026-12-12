from fastapi import APIRouter

from app.modules.audit.router import router as audit
from app.modules.auth.router import router as auth
from app.modules.branches.router import router as branches
from app.modules.customers.router import router as customers
from app.modules.employees.router import router as employees
from app.modules.expenses.router import router as expenses
from app.modules.harvests.router import router as harvests
from app.modules.hives.router import router as hives
from app.modules.inspections.router import router as inspections
from app.modules.inventory.router import router as inventory
from app.modules.notifications.router import router as notifications
from app.modules.payments.router import router as payments
from app.modules.products.router import router as products
from app.modules.public.router import router as public
from app.modules.reports.router import router as reports
from app.modules.sales.router import router as sales
from app.modules.settings.router import router as settings
from app.modules.users.router import router as users

api_router = APIRouter(prefix="/api/v1")
for module_router in (
    auth,
    users,
    branches,
    settings,
    hives,
    inspections,
    harvests,
    products,
    customers,
    sales,
    payments,
    employees,
    expenses,
    inventory,
    notifications,
    reports,
    audit,
    public,
):
    api_router.include_router(module_router)
