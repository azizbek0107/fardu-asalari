"""Employees, expenses, inventory, reports, notifications, jobs, settings, health."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import jobs
from app.core.database import SessionLocal
from app.seed import seed
from app.shared import clock
from tests.conftest import Api, Factory, code

TODAY = {"date_from": "2026-01-01", "date_to": "2099-12-31"}


def employee(**fields: Any) -> dict[str, Any]:
    return {
        "full_name": "Karim Karimov",
        "phone": "901234567",
        "position": "Kassir",
        "salary_amount": "4000000.00",
        "hired_on": "2026-01-05",
        **fields,
    }


def test_employee_lifecycle(admin: Api, make: Factory) -> None:
    shifts = [{"weekday": 1, "start_time": "09:00", "end_time": "18:00"}]
    created = admin.post("/employees", employee(shifts=shifts))
    assert created["shifts"] == [{"weekday": 1, "start_time": "09:00:00", "end_time": "18:00:00"}]
    url = f"/employees/{created['id']}"
    admin.put(url, employee(status="TERMINATED"), 422)
    admin.put(url, employee(terminated_on="2025-01-01", status="TERMINATED"), 422)
    admin.put(url, employee(salary_type="PERCENT", salary_amount="150"), 422)
    gone = admin.put(url, employee(status="TERMINATED", terminated_on="2026-06-01"))
    assert gone["status"] == "TERMINATED" and gone["shifts"] == []
    assert admin.get("/employees", search="karim")["total"] == 1
    assert admin.get("/employees", status="ACTIVE")["total"] == 0


def test_user_is_linked_to_one_employee(admin: Api) -> None:
    me = admin.get("/auth/me")["id"]
    admin.post("/employees", employee(user_id=me))
    error = admin.post("/employees", employee(user_id=me), 409)
    assert error["error"]["message"] == "Bu foydalanuvchi boshqa xodimga biriktirilgan"


def expense(make: Factory, amount: str = "500000.00", **fields: Any) -> dict[str, Any]:
    return {
        "category": "RENT",
        "amount": amount,
        "spent_on": clock.today().isoformat(),
        "method_id": make.method(),
        **fields,
    }


def test_expense_is_voided_not_deleted(admin: Api, make: Factory) -> None:
    created = admin.post("/expenses", expense(make))
    admin.post("/expenses", expense(make, "0"), 422)
    future = (clock.today() + timedelta(days=1)).isoformat()
    admin.post("/expenses", expense(make, spent_on=future), 422)
    url = f"/expenses/{created['id']}/void"
    assert admin.post(url, {"reason": "xato kiritilgan"}, 200)["voided_at"]
    assert code(admin.post(url, {"reason": "yana bir"}, 409)) == "already_voided"
    assert admin.get("/expenses")["total"] == 0
    assert admin.get("/expenses", include_voided=True)["total"] == 1


def test_inventory_movements(admin: Api) -> None:
    item = admin.post("/inventory", {"name": "Protein", "sku": "PR-1", "min_quantity": "3"})
    admin.post("/inventory", {"name": "Boshqa", "sku": "PR-1"}, 409)
    url = f"/inventory/{item['id']}/movements"
    admin.post(url, {"type": "PURCHASE", "quantity": "10", "unit_price": "90000"})
    assert admin.post(url, {"type": "SALE", "quantity": "7"})["quantity"] == "3.000"
    assert code(admin.post(url, {"type": "SALE", "quantity": "4"}, 422)) == "not_enough_stock"
    assert admin.post(url, {"type": "ADJUSTMENT", "quantity": "2.5"})["is_low"] is True
    assert code(admin.post(url, {"type": "ADJUSTMENT", "quantity": "2.5"}, 422)) == "no_change"
    admin.post(url, {"type": "SALE", "quantity": "0"}, 422)
    history = admin.get(url)["items"]
    assert [m["delta"] for m in history] == ["-0.500", "-7.000", "10.000"]
    assert admin.get("/inventory", low_only=True)["total"] == 1
    notes = [n for n in admin.get("/notifications")["items"] if n["type"] == "LOW_STOCK"]
    assert len(notes) == 1  # once a day per item


def test_parallel_sales_never_oversell(admin: Api) -> None:
    item = admin.post("/inventory", {"name": "Suv"})
    url = f"/inventory/{item['id']}/movements"
    admin.post(url, {"type": "PURCHASE", "quantity": "3"})

    def sell(_: int) -> int:
        payload = {"type": "SALE", "quantity": "1"}
        return admin.client.post(f"/api/v1{url}", headers=admin.headers, json=payload).status_code

    with ThreadPoolExecutor(6) as pool:
        assert sorted(pool.map(sell, range(6))) == [201] * 3 + [422] * 3


@pytest.fixture
def books(admin: Api, make: Factory) -> Any:
    """300 000 sold on credit, 200 000 paid cash + 50 000 card, 30 000 refunded, 100 000 spent.

    The apiary: one hive inspected today, 30 kg of honey harvested from it.
    """
    hive = make.hive(installed_on=(clock.today() - timedelta(days=20)).isoformat())
    admin.post("/inspections", {"hive_id": hive["id"], "strength": 8, "queen_seen": True})
    honey = make.product(name="Paxta asali", price="100000.00")
    make.harvest(honey["id"], "30", hive_id=hive["id"])
    customer = make.customer()
    sale = make.sell(honey["id"], "3", "200000.00", customer_id=customer["id"])
    card = {
        "customer_id": customer["id"],
        "sale_id": sale["id"],
        "method_id": make.method("CARD"),
        "amount": "50000.00",
    }
    payment = admin.post("/payments", card)
    admin.post(f"/payments/{payment['id']}/refund", {"amount": "30000.00", "reason": "xato"})
    admin.post("/expenses", expense(make, "100000.00"))
    voided = admin.post("/expenses", expense(make, "999.00"))
    admin.post(f"/expenses/{voided['id']}/void", {"reason": "xato"}, 200)
    return sale


def test_financial_report(admin: Api, make: Factory, books: Any) -> None:
    today = clock.today()
    span = {"date_from": (today - timedelta(days=6)).isoformat(), "date_to": today.isoformat()}
    report = admin.get("/reports/financial", **span)
    s = report["summary"]
    assert (s["income"], s["refunds"], s["revenue"]) == ("250000.00", "30000.00", "220000.00")
    assert (s["expenses"], s["profit"], s["outstanding_debt"]) == ("100000.00", "120000.00", "80000.00")
    assert s["payment_count"] == 2
    assert len(report["series"]) == 7
    assert report["series"][-1]["revenue"] == "220000.00" and report["series"][0]["revenue"] == "0"
    assert {m["name"]: m["revenue"] for m in report["by_method"]} == {
        "Naqd": "200000.00",
        "Karta": "20000.00",
    }
    assert report["by_cashier"][0]["refunds"] == "30000.00"
    card_only = admin.get("/reports/financial", method_id=make.method("CARD"), **span)
    assert card_only["summary"]["revenue"] == "20000.00"
    other_product = admin.get("/reports/financial", product_id=make.product()["id"], **span)
    assert other_product["summary"]["revenue"] == "0"


@pytest.mark.parametrize("group", ["day", "week", "month", "year"])
def test_report_grouping(admin: Api, books: Any, group: str) -> None:
    today = clock.today()
    span = {"date_from": (today - timedelta(days=30)).isoformat(), "date_to": today.isoformat()}
    financial = admin.get("/reports/financial", group_by=group, **span)
    assert sum(float(p["revenue"]) for p in financial["series"]) == 220000
    production = admin.get("/reports/production", group_by=group, **span)
    assert sum(float(p["honey_kg"]) for p in production["series"]) == 30
    assert sum(float(p["sold_kg"]) for p in production["series"]) == 3
    assert sum(p["inspections"] for p in production["series"]) == 1


def test_production_report(admin: Api, books: Any) -> None:
    today = clock.today().isoformat()
    report = admin.get("/reports/production", date_from=today, date_to=today)
    assert report["summary"] == {
        "honey_kg": "30.000",
        "harvest_count": 1,
        "inspections": 1,
        "treatments": 0,
        "sales_count": 1,
        "sales_amount": "300000.00",
        "new_customers": 1,
    }
    row = report["by_product"][0]
    assert (row["harvested"], row["sold"], row["stock"]) == ("30.000", "3.000", "27.000")
    assert report["by_branch"][0]["honey_per_hive"] == "30.0"


def test_report_day_boundaries_follow_farm_timezone(
    admin: Api, make: Factory, set_now: Callable[[datetime], None], login: Callable[..., Api]
) -> None:
    set_now(datetime(2026, 3, 11, 0, 30))  # noqa: DTZ001 (10 March 19:30 UTC)
    make.api = login("SUPER_ADMIN")
    make.sell(make.stocked_product(price="1000.00")["id"], "1", "1000.00")
    day = {"date_from": "2026-03-11", "date_to": "2026-03-11"}
    assert make.api.get("/reports/financial", **day)["summary"]["revenue"] == "1000.00"
    before = {"date_from": "2026-03-10", "date_to": "2026-03-10"}
    assert make.api.get("/reports/financial", **before)["summary"]["revenue"] == "0"
    assert make.api.get("/payments", **day)["total"] == 1


def test_bad_ranges(admin: Api) -> None:
    admin.get("/reports/financial", 422, date_from="2026-02-01", date_to="2026-01-01")
    admin.get("/reports/financial", 422, date_from="2000-01-01", date_to="2026-01-01")
    admin.get("/reports/financial", 422, date_from="2024-01-01", date_to="2026-01-01", group_by="day")


def test_csv_export(admin: Api, make: Factory) -> None:
    customer = make.customer(full_name='=HYPERLINK("http://evil")')
    make.sell(make.stocked_product(price="5000.00")["id"], "1", "5000.00", customer_id=customer["id"])
    today = clock.today().isoformat()
    content = admin.get("/reports/payments.csv", date_from=today, date_to=today).content.decode("utf-8-sig")
    assert "'=HYPERLINK" in content and "5000.00" in content


def test_dashboard_numbers(admin: Api, make: Factory, books: Any) -> None:
    make.hive(strength=2)
    queenless = make.hive(installed_on=(clock.today() - timedelta(days=40)).isoformat())
    admin.post(f"/hives/{queenless['id']}/status", {"status": "QUEENLESS"}, 200)
    data = admin.get("/dashboard")
    assert data["live_hives"] == 3 and data["queenless_hives"] == 1 and data["weak_hives"] == 1
    assert data["overdue_inspections"] == 1 and data["inspections_today"] == 1
    assert data["honey_kg_month"] == "30.000" and data["honey_stock_kg"] == "27.000"
    assert data["sales_today"] == 1
    assert data["today_revenue"] == "220000.00" and data["month_profit"] == "120000.00"
    assert len(data["last_days"]) == 14 and data["last_days"][-1]["honey_kg"] == "30.000"


def test_notifications_are_generated_once(admin: Api, make: Factory, db: Session) -> None:
    make.hive(installed_on=(clock.today() - timedelta(days=30)).isoformat())
    customer = make.customer()
    make.sell(make.stocked_product()["id"], "1", customer_id=customer["id"])
    fresh = make.customer()
    make.sell(make.stocked_product()["id"], "1", customer_id=fresh["id"])
    db.execute(text("UPDATE sales SET sold_on = sold_on - 5 WHERE customer_id = :c"), {"c": customer["id"]})
    db.commit()
    assert all(v is not None for v in jobs.run_all().values())
    jobs.run_all()
    items = admin.get("/notifications", page_size=100)["items"]
    # Overdue hive once; only the old credit sale is announced as debt.
    assert sorted(n["type"] for n in items) == ["DEBT", "INSPECTION_DUE"]
    debt = next(n for n in items if n["type"] == "DEBT")
    assert debt["customer_id"] == customer["id"]


def test_read_state_is_per_user(admin: Api, make: Factory, login: Callable[..., Api]) -> None:
    make.hive(installed_on="2025-01-01")
    make.hive(installed_on="2025-01-01")
    jobs.run_all()
    other = login("MANAGER")
    assert admin.get("/notifications/unread-count")["unread"] == 2
    first = admin.get("/notifications")["items"][0]
    admin.post(f"/notifications/{first['id']}/read", status=204)
    admin.post(f"/notifications/{first['id']}/read", status=204)
    assert admin.get("/notifications/unread-count")["unread"] == 1
    admin.post("/notifications/read-all", status=204)
    assert admin.get("/notifications", unread_only=True)["total"] == 0
    assert other.get("/notifications/unread-count")["unread"] == 2


def test_failing_job_does_not_stop_others(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(_: Session) -> int:
        raise RuntimeError("boom")

    monkeypatch.setattr(jobs, "JOBS", (broken, jobs.purge_auth_data))
    assert jobs.run_all() == {"broken": None, "purge_auth_data": 0}


def test_jobs_skip_while_another_worker_runs(db: Session) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": jobs.LOCK_ID})
    assert jobs.run_all() == {}


def test_last_branch_cannot_be_disabled(admin: Api, make: Factory) -> None:
    url = f"/branches/{make.main_branch()}"
    assert code(admin.patch(url, {"is_active": False}, 422)) == "last_branch"
    admin.post("/branches", {"name": "asosiy PASEKA"}, 409)


def test_seed_is_repeatable_and_keeps_edits(admin: Api, db: Session) -> None:
    role = next(r for r in admin.get("/roles") if r["code"] == "BEEKEEPER")
    admin.patch(f"/roles/{role['id']}", {"permissions": ["hives.read"]})
    with SessionLocal.begin() as session:
        seed(session)
    roles = {r["code"]: [p["code"] for p in r["permissions"]] for r in admin.get("/roles")}
    assert roles["BEEKEEPER"] == ["hives.read"] and len(roles) == 6
    assert len(admin.get("/payment-methods")) == 6


def test_health(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/ready").json() == {"status": "ready"}

    class Broken:
        def connect(self) -> None:
            from sqlalchemy.exc import OperationalError

            raise OperationalError("x", {}, Exception("down"))

    monkeypatch.setattr("app.main.engine", Broken())
    assert client.get("/health/ready").status_code == 503


def test_unexpected_error_hides_details(
    admin: Api, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def explode(*_: object, **__: object) -> None:
        raise RuntimeError("secret internals")

    monkeypatch.setattr("app.modules.customers.service.CustomerService.page", explode)
    response = admin.client.get("/api/v1/customers", headers=admin.headers)
    assert response.status_code == 500 and "secret" not in response.text
    assert "secret internals" in caplog.text  # the log has the traceback


def test_security_headers_and_no_cors_by_default(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": "https://evil.example"})
    assert response.headers["x-frame-options"] == "DENY" and response.headers["x-request-id"]
    assert "access-control-allow-origin" not in response.headers
