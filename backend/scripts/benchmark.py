"""Fills a *_perf database with synthetic rows and times the main endpoints.

    DATABASE_URL=postgresql://.../asalari_perf python scripts/benchmark.py [customers]

The database is wiped first; its name must end with "_perf".
"""

import os
import statistics
import sys
import time

os.environ.update(
    ENVIRONMENT="test", JWT_SECRET="benchmark-" + "x" * 40, COOKIE_SECURE="false", LOG_LEVEL="ERROR"
)

from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from alembic import command
from app.core.config import BACKEND_DIR
from app.core.database import SessionLocal, engine
from app.core.security import hash_password
from app.main import app
from app.modules.users.models import Role, User
from app.seed import seed

FILL = """
INSERT INTO products (id, name, category, unit, price, wholesale_price, stock, min_stock, description, is_public, is_active)
SELECT gen_random_uuid(), 'Asal ' || k, 'HONEY', 'KG', 100000 + k * 10000, 90000 + k * 10000, 0, 10, '', true, true
FROM generate_series(1, 8) k;

INSERT INTO hives (id, code, qr_token, branch_id, hive_type, status, breed, queen_year, queen_marked, frames, supers,
                   strength, temper, origin, installed_on, last_inspected_on, notes)
SELECT gen_random_uuid(), 'H-' || k, 'AAPERF' || k, (SELECT id FROM branches LIMIT 1), 'DADANT',
       CASE WHEN k % 40 = 0 THEN 'QUEENLESS' ELSE 'ACTIVE' END, 'Karpat', 2022 + k % 4, false, 10, k % 3,
       1 + k % 10, 'NORMAL', '', current_date - 400, current_date - (k % 20), ''
FROM generate_series(1, :n / 20) k;

INSERT INTO inspections (id, hive_id, branch_id, inspected_on, queen_seen, eggs_seen, queen_cells, brood_frames,
                         honey_frames, strength, temper, disease, weather, notes, next_action)
SELECT gen_random_uuid(), h.id, h.branch_id, current_date - v * 10, true, true, 0, 5, 3, h.strength, 'NORMAL',
       'NONE', '', '', ''
FROM hives h CROSS JOIN generate_series(0, 19) v;

INSERT INTO customers (id, code, full_name, phone, kind, company, address, notes, status, registered_on, created_at)
SELECT gen_random_uuid(), 'MJ-' || (1000 + k), 'Xaridor ' || k || CASE WHEN k % 7 = 0 THEN ' Karimov' ELSE '' END,
       '+99890' || lpad(k::text, 7, '0'), CASE WHEN k % 10 = 0 THEN 'SHOP' ELSE 'RETAIL' END, '', '', '', 'ACTIVE',
       current_date - (k % 700), now() - make_interval(days => k % 700)
FROM generate_series(1, :n) k;

INSERT INTO sales (id, branch_id, customer_id, sold_on, subtotal, discount, total, paid_amount, status, note)
SELECT gen_random_uuid(), (SELECT id FROM branches LIMIT 1), c.id, c.registered_on + v * 30, 300000, 0, 300000,
       CASE WHEN v = 0 AND c.code LIKE '%3' THEN 100000 ELSE 300000 END, 'COMPLETED', ''
FROM customers c CROSS JOIN generate_series(0, 2) v;

INSERT INTO sale_items (id, sale_id, position, product_id, quantity, unit_price, line_total)
SELECT gen_random_uuid(), s.id, 1, (SELECT id FROM products ORDER BY md5(s.id::text) LIMIT 1), 2.5, 120000, 300000
FROM sales s;

INSERT INTO payments (id, kind, purpose, customer_id, sale_id, branch_id, method_id, amount, note, paid_at)
SELECT gen_random_uuid(), 'PAYMENT', 'SALE', s.customer_id, s.id, s.branch_id,
       (SELECT id FROM payment_methods WHERE code = 'CASH'), s.paid_amount, '', s.sold_on + interval '12 hours'
FROM sales s
"""


def main() -> None:
    customers = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000
    if not (engine.url.database or "").endswith("_perf"):
        raise SystemExit("Refusing to wipe a database whose name does not end with _perf")
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")
    with SessionLocal.begin() as db:
        seed(db)
        role = db.query(Role).filter_by(code="SUPER_ADMIN").one()
        db.add(
            User(
                username="bench",
                full_name="Bench",
                password_hash=hash_password("Bench-Parol-1"),
                roles=[role],
            )
        )
    with engine.begin() as c:
        c.execute(text("SET statement_timeout = 0"))
        for statement in FILL.split(";\n\n"):
            c.execute(text(statement), {"n": customers} if ":n" in statement else {})
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(text("VACUUM ANALYZE"))
        for table in ("hives", "inspections", "customers", "sales", "payments"):
            print(f"{table}: {c.scalar(text(f'SELECT count(*) FROM {table}'))}")  # noqa: S608

    client = TestClient(app)
    token = client.post("/api/v1/auth/login", json={"username": "bench", "password": "Bench-Parol-1"}).json()
    headers = {"Authorization": f"Bearer {token['access_token']}"}
    item = client.get("/api/v1/customers", headers=headers).json()["items"][0]
    today, year = time.strftime("%Y-%m-%d"), str(int(time.strftime("%Y")) - 1) + time.strftime("-%m-%d")
    span = f"date_from={year}&date_to={today}&group_by=month"
    print(f"{'endpoint':<52}{'median ms':>10}{'max ms':>9}{'KB':>7}")
    for path in (
        "/auth/me",
        "/dashboard",
        "/hives",
        "/hives?attention=OVERDUE",
        "/hives/summary",
        "/inspections",
        "/customers",
        "/customers?page=900",
        "/customers?search=karimov",
        "/customers?search=900 123 4",
        "/customers?has_debt=true&sort=-debt",
        f"/customers/{item['id']}",
        "/sales",
        "/sales?has_debt=true",
        "/payments",
        f"/reports/financial?{span}",
        f"/reports/production?{span}",
        "/notifications/reminders",
    ):
        times = []
        for _ in range(9):
            start = time.perf_counter()
            response = client.get("/api/v1" + path, headers=headers)
            times.append((time.perf_counter() - start) * 1000)
            assert response.status_code == 200, response.text  # noqa: S101
        print(
            f"{path[:50]:<52}{statistics.median(times):>10.1f}{max(times):>9.1f}{len(response.content) / 1024:>7.1f}"
        )


if __name__ == "__main__":
    main()
