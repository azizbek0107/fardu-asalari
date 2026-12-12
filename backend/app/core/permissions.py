from enum import StrEnum


class P(StrEnum):
    """Every permission the API checks."""

    DASHBOARD_READ = "dashboard.read"
    HIVES_READ = "hives.read"
    HIVES_MANAGE = "hives.manage"
    INSPECTIONS_CREATE = "inspections.create"
    TREATMENTS_MANAGE = "treatments.manage"
    HARVESTS_READ = "harvests.read"
    HARVESTS_MANAGE = "harvests.manage"
    PRODUCTS_MANAGE = "products.manage"
    CUSTOMERS_READ = "customers.read"
    CUSTOMERS_MANAGE = "customers.manage"
    CUSTOMERS_DELETE = "customers.delete"
    SALES_READ = "sales.read"
    SALES_CREATE = "sales.create"
    SALES_CANCEL = "sales.cancel"
    SALES_DISCOUNT = "sales.discount"
    PAYMENTS_READ = "payments.read"
    PAYMENTS_CREATE = "payments.create"
    PAYMENTS_REFUND = "payments.refund"
    EMPLOYEES_MANAGE = "employees.manage"
    REPORTS_READ = "reports.read"
    EXPENSES_READ = "expenses.read"
    EXPENSES_MANAGE = "expenses.manage"
    INVENTORY_READ = "inventory.read"
    INVENTORY_MANAGE = "inventory.manage"
    NOTIFICATIONS_READ = "notifications.read"
    SETTINGS_MANAGE = "settings.manage"
    BRANCHES_MANAGE = "branches.manage"
    USERS_MANAGE = "users.manage"
    AUDIT_READ = "audit.read"


PERMISSION_LABELS: dict[P, str] = {
    P.DASHBOARD_READ: "Boshqaruv panelini ko'rish",
    P.HIVES_READ: "Ari oilalari va ko'riklarni ko'rish",
    P.HIVES_MANAGE: "Ari oilalarini boshqarish",
    P.INSPECTIONS_CREATE: "Uya ko'rigini yozish",
    P.TREATMENTS_MANAGE: "Davolash yozuvlarini boshqarish",
    P.HARVESTS_READ: "Hosilni ko'rish",
    P.HARVESTS_MANAGE: "Hosilni qayd etish",
    P.PRODUCTS_MANAGE: "Mahsulot va narxlarni boshqarish",
    P.CUSTOMERS_READ: "Mijozlarni ko'rish",
    P.CUSTOMERS_MANAGE: "Mijoz qo'shish va tahrirlash",
    P.CUSTOMERS_DELETE: "Mijozni o'chirish",
    P.SALES_READ: "Sotuvlarni ko'rish",
    P.SALES_CREATE: "Sotuv qilish",
    P.SALES_CANCEL: "Sotuvni bekor qilish",
    P.SALES_DISCOUNT: "Chegirma berish",
    P.PAYMENTS_READ: "To'lovlarni ko'rish",
    P.PAYMENTS_CREATE: "To'lov qabul qilish",
    P.PAYMENTS_REFUND: "To'lovni qaytarish",
    P.EMPLOYEES_MANAGE: "Xodimlarni boshqarish",
    P.REPORTS_READ: "Hisobotlarni ko'rish",
    P.EXPENSES_READ: "Xarajatlarni ko'rish",
    P.EXPENSES_MANAGE: "Xarajatlarni boshqarish",
    P.INVENTORY_READ: "Omborni ko'rish",
    P.INVENTORY_MANAGE: "Omborni boshqarish",
    P.NOTIFICATIONS_READ: "Bildirishnomalarni ko'rish",
    P.SETTINGS_MANAGE: "Sozlamalarni boshqarish",
    P.BRANCHES_MANAGE: "Pasekalarni boshqarish",
    P.USERS_MANAGE: "Foydalanuvchi va rollarni boshqarish",
    P.AUDIT_READ: "Audit jurnalini ko'rish",
}

SUPER_ADMIN = "SUPER_ADMIN"

_APIARY = {
    P.DASHBOARD_READ,
    P.HIVES_READ,
    P.HIVES_MANAGE,
    P.INSPECTIONS_CREATE,
    P.TREATMENTS_MANAGE,
    P.HARVESTS_READ,
    P.HARVESTS_MANAGE,
    P.INVENTORY_READ,
    P.INVENTORY_MANAGE,
    P.NOTIFICATIONS_READ,
}

_SHOP = {
    P.DASHBOARD_READ,
    P.CUSTOMERS_READ,
    P.CUSTOMERS_MANAGE,
    P.SALES_READ,
    P.SALES_CREATE,
    P.PAYMENTS_READ,
    P.PAYMENTS_CREATE,
    P.HARVESTS_READ,
    P.INVENTORY_READ,
    P.NOTIFICATIONS_READ,
}

# code -> (label, default permissions). Defaults are applied only when a role is first created,
# so later edits made by an administrator are never overwritten.
DEFAULT_ROLES: dict[str, tuple[str, set[P]]] = {
    SUPER_ADMIN: ("Bosh administrator", set(P)),
    "ADMIN": ("Administrator", set(P) - {P.BRANCHES_MANAGE}),
    "MANAGER": (
        "Menejer",
        set(P) - {P.USERS_MANAGE, P.SETTINGS_MANAGE, P.BRANCHES_MANAGE, P.AUDIT_READ, P.CUSTOMERS_DELETE},
    ),
    "BEEKEEPER": ("Asalarichi", _APIARY),
    "SELLER": ("Sotuvchi / kassir", _SHOP),
    "ACCOUNTANT": (
        "Buxgalter",
        {
            P.DASHBOARD_READ,
            P.CUSTOMERS_READ,
            P.SALES_READ,
            P.PAYMENTS_READ,
            P.PAYMENTS_REFUND,
            P.REPORTS_READ,
            P.EXPENSES_READ,
            P.EXPENSES_MANAGE,
            P.HARVESTS_READ,
            P.INVENTORY_READ,
            P.NOTIFICATIONS_READ,
        },
    ),
}
