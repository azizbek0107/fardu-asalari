# Database arxitekturasi

PostgreSQL 17, 32 jadval, SQLAlchemy 2.0 modellari `backend/app/modules/*/models.py` da, migration `backend/alembic/versions` da.

```mermaid
erDiagram
  USERS }o--o{ ROLES : user_roles
  ROLES }o--o{ PERMISSIONS : role_permissions
  USERS ||--o{ AUTH_SESSIONS : ""
  AUTH_SESSIONS ||--o{ REFRESH_TOKENS : ""
  BRANCHES ||--o{ USERS : ""
  BRANCHES ||--o{ HIVES : "paseka"
  HIVES ||--o{ INSPECTIONS : ""
  HIVES ||--o{ TREATMENTS : ""
  HIVES ||--o{ HARVESTS : ""
  PRODUCTS ||--o{ HARVESTS : ""
  PRODUCTS ||--o{ PRODUCT_MOVEMENTS : ""
  HARVESTS ||--o{ PRODUCT_MOVEMENTS : ""
  SALES ||--o{ PRODUCT_MOVEMENTS : ""
  CUSTOMERS ||--o{ SALES : ""
  SALES ||--o{ SALE_ITEMS : ""
  PRODUCTS ||--o{ SALE_ITEMS : ""
  SALES ||--o{ PAYMENTS : ""
  CUSTOMERS ||--o{ PAYMENTS : ""
  PAYMENTS ||--o{ PAYMENTS : refund_of
  PAYMENT_METHODS ||--o{ PAYMENTS : ""
  INVENTORY_ITEMS ||--o{ INVENTORY_TRANSACTIONS : ""
  BRANCHES ||--o{ EXPENSES : ""
  HIVES ||--o{ NOTIFICATIONS : ""
  CUSTOMERS ||--o{ NOTIFICATIONS : ""
```

Bundan tashqari: `audit_logs`, `farm_settings` (bitta qator), `login_attempts`, `password_reset_tokens`, `password_reset_codes`, `notification_reads`, `customer_reminders`, `employees`, `employee_shifts`.

## Bazaning o'zi kafolatlaydigan qoidalar
| Qoida | Mexanizm |
|---|---|
| To'lov, audit, ombor va mahsulot harakatini o'zgartirib/o'chirib bo'lmaydi | `reject_mutation()` trigger |
| `0 <= paid_amount <= total`, `total = subtotal - discount` | CHECK |
| Mahsulot qoldig'i va harakatdan keyingi qoldiq manfiy emas | CHECK |
| Oila kuchi 1..10, ramkalar, ona ari yili chegarada | CHECK |
| Davolash muddati davolash sanasidan oldin emas | CHECK |
| Bekor qilingan yozuvda sabab bor | CHECK `(voided_at IS NULL) = (void_reason IS NULL)` |
| Uya raqami yagona | unique |
| Tirik mijozlar orasida telefon yagona | partial unique indeks |
| Moliyaviy va oila tarixi kaskad bilan yo'qolmaydi | `ON DELETE RESTRICT` (test bilan qo'riqlanadi) |
| Takroriy sotuv yoki to'lov yo'q | `idempotency_key` unique |

Pul `NUMERIC(14,2)`, miqdor `NUMERIC(12,3)`, vaqt `TIMESTAMPTZ` (UTC), kalitlar UUID. Enum'lar `VARCHAR + CHECK`. Soft delete: `customers`; uya arxivlanadi (`archived_at`); ko'rik, davolash, hosil, xarajat bekor qilinadi (`voided_at`); sotuv bekor qilinadi (`status = CANCELLED`); mahsulot arxivlanadi.

Sequence'lar: `customer_no_seq` (MJ-1001...), `sale_no_seq`, `receipt_no_seq`.

## Migration qoidalari
- `alembic revision --autogenerate -m "..."`, natijani o'qib chiqish, `upgrade`/`downgrade` sinash.
- Model va migration farqi `test_migrations_up_down_up_and_match_models` da tekshiriladi.
- Ma'lumot yo'qotadigan o'zgarish: avval [backup](BACKUP.md), so'ng ikki bosqichda (avval yangi ustun, keyingi relizda eskisini olib tashlash).
- Seed migration ichida emas: `python -m app.cli seed`.
