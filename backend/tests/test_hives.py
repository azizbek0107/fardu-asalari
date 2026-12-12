from datetime import date, datetime, timedelta
from typing import Any

import pytest

from app.jobs import run_all
from app.shared import clock
from tests.conftest import Api, Factory, code


def inspect(api: Api, hive_id: str, status: int = 201, **fields: Any) -> Any:
    return api.post("/inspections", {"hive_id": hive_id, "strength": 7, **fields}, status)


def test_hive_lifecycle(admin: Api, make: Factory) -> None:
    hive = make.hive(code="a-7", breed="Karpat", queen_year=2025)
    assert hive["code"] == "A-7" and hive["status"] == "ACTIVE" and hive["branch_name"] == "Asosiy paseka"
    assert code(admin.post("/hives", {"code": "A-7"}, 409)) == "hive_code_taken"
    admin.post("/hives", {"code": "A 7!"}, 422)
    assert admin.get("/hives/scan/A-7")["id"] == hive["id"]
    assert admin.get("/hives/refs")[0]["code"] == "A-7"
    svg = admin.get(f"/hives/{hive['id']}/qr.svg")
    assert svg.text.startswith("<svg")

    sold = admin.post(f"/hives/{hive['id']}/status", {"status": "SOLD", "note": "qo'shniga"}, 200)
    assert sold["status"] == "SOLD" and sold["closed_on"] == clock.today().isoformat()
    assert admin.get("/hives")["total"] == 0  # live only by default
    assert admin.get("/hives", live_only=False)["total"] == 1
    assert code(inspect(admin, hive["id"], 422)) == "hive_closed"

    admin.delete(f"/hives/{hive['id']}")
    make.hive(code="A-7")  # the painted number is free again


def test_inspection_updates_colony(admin: Api, make: Factory) -> None:
    hive = make.hive(strength=5, installed_on=(clock.today() - timedelta(days=30)).isoformat())
    first = inspect(admin, hive["id"], queen_seen=True, brood_frames=6, honey_frames=3, strength=8)
    assert first["hive_code"] == hive["code"] and first["inspector_name"] == "Test SUPER_ADMIN"
    state = admin.get(f"/hives/{hive['id']}")
    assert state["strength"] == 8 and state["last_inspected_on"] == clock.today().isoformat()
    assert state["days_since_inspection"] == 0 and not state["is_overdue"]

    # A back-dated inspection does not overwrite the newer picture.
    inspect(admin, hive["id"], strength=3, inspected_on=(clock.today() - timedelta(days=2)).isoformat())
    assert admin.get(f"/hives/{hive['id']}")["strength"] == 8

    admin.post(f"/inspections/{first['id']}/void", {"reason": "xato uya"}, 200)
    state = admin.get(f"/hives/{hive['id']}")
    assert (
        state["strength"] == 3
        and state["last_inspected_on"] == (clock.today() - timedelta(days=2)).isoformat()
    )
    assert admin.get("/inspections", hive_id=hive["id"])["total"] == 1

    tomorrow = (clock.today() + timedelta(days=1)).isoformat()
    assert code(inspect(admin, hive["id"], 422, inspected_on=tomorrow)) == "date_in_future"


def test_queenless_and_disease_notify(admin: Api, make: Factory) -> None:
    hive = make.hive()
    inspect(admin, hive["id"], set_status="QUEENLESS", disease="AMERICAN_FOULBROOD")
    assert admin.get(f"/hives/{hive['id']}")["status"] == "QUEENLESS"
    types = {n["type"] for n in admin.get("/notifications")["items"]}
    assert {"QUEENLESS", "DISEASE"} <= types
    assert code(inspect(admin, hive["id"], 422, set_status="DEAD")) == "status_invalid"


def test_attention_filters(admin: Api, make: Factory, set_now: Any) -> None:
    old = make.hive(installed_on=(clock.today() - timedelta(days=40)).isoformat(), strength=2)
    make.hive(queen_year=2020)
    fresh = make.hive()
    inspect(admin, fresh["id"])
    assert [h["id"] for h in admin.get("/hives", attention="OVERDUE")["items"]] == [old["id"]]
    assert [h["id"] for h in admin.get("/hives", attention="WEAK")["items"]] == [old["id"]]
    assert admin.get("/hives", attention="OLD_QUEEN")["total"] == 1
    summary = admin.get("/hives/summary")
    assert summary["total_live"] == 3 and summary["overdue"] == 1 and summary["weak"] == 1


def test_treatment_blocks_harvest_until_withdrawal_ends(admin: Api, make: Factory, set_now: Any) -> None:
    set_now(datetime(2026, 6, 1, 9, 0))  # noqa: DTZ001
    hive, other = make.hive(), make.hive()
    honey = make.product()
    treated = admin.post(
        "/treatments",
        {"hive_ids": [hive["id"]], "disease": "VARROA", "medicine": "Oksal kislota", "withdrawal_days": 10},
    )
    assert treated[0]["withdrawal_until"] == "2026-06-11" and treated[0]["is_active"]
    assert admin.get(f"/hives/{hive['id']}")["withdrawal_until"] == "2026-06-11"
    assert admin.get("/hives", attention="UNDER_TREATMENT")["total"] == 1

    refused = make.api.post(
        "/harvests", {"hive_id": hive["id"], "product_id": honey["id"], "quantity": "8"}, 422
    )
    assert code(refused) == "withdrawal_period" and "11.06.2026" in refused["error"]["message"]
    # Pooled honey from the whole apiary is refused too: it would mix in the treated colony.
    assert (
        code(make.api.post("/harvests", {"product_id": honey["id"], "quantity": "8"}, 422))
        == "withdrawal_period"
    )
    make.harvest(honey["id"], "8", hive_id=other["id"])

    set_now(datetime(2026, 6, 12, 9, 0))  # noqa: DTZ001
    make.harvest(honey["id"], "12", hive_id=hive["id"])
    assert admin.get(f"/products/{honey['id']}")["stock"] == "20.000"
    run_all()
    assert "WITHDRAWAL_ENDED" in {n["type"] for n in admin.get("/notifications")["items"]}


def test_default_withdrawal_and_void(admin: Api, make: Factory) -> None:
    hive = make.hive()
    treated = admin.post(
        "/treatments", {"hive_ids": [hive["id"], hive["id"]], "disease": "NOSEMA", "medicine": "Nozemat"}
    )
    assert len(treated) == 1
    assert date.fromisoformat(treated[0]["withdrawal_until"]) == clock.today() + timedelta(days=14)
    admin.post(f"/treatments/{treated[0]['id']}/void", {"reason": "noto'g'ri uya"}, 200)
    assert admin.get("/treatments", active_only=True)["total"] == 0


def test_harvest_void_returns_stock_unless_sold(admin: Api, make: Factory) -> None:
    honey = make.product()
    harvest = make.harvest(honey["id"], "10", moisture="18.5", frames=6)
    assert harvest["product_name"] == honey["name"] and harvest["unit"] == "KG"
    make.sell(honey["id"], "4", paid="480000.00")
    assert code(admin.post(f"/harvests/{harvest['id']}/void", {"reason": "xato"}, 422)) == "not_enough_stock"
    second = make.harvest(honey["id"], "5")
    admin.post(f"/harvests/{second['id']}/void", {"reason": "ikki marta yozilgan"}, 200)
    assert admin.get(f"/products/{honey['id']}")["stock"] == "6.000"
    totals = admin.get("/harvests/totals", date_from="2020-01-01", date_to=clock.today().isoformat())
    assert totals["by_product"][0]["quantity"] == "10.000"


def test_overdue_job_notifies_once(admin: Api, make: Factory) -> None:
    make.hive(installed_on=(clock.today() - timedelta(days=30)).isoformat())
    run_all()
    run_all()
    due = [n for n in admin.get("/notifications")["items"] if n["type"] == "INSPECTION_DUE"]
    assert len(due) == 1


@pytest.mark.parametrize("role", ["SELLER", "ACCOUNTANT"])
def test_shop_staff_cannot_touch_hives(login: Any, make: Factory, role: str) -> None:
    hive = make.hive()
    api = login(role)
    api.post("/inspections", {"hive_id": hive["id"], "strength": 5}, 403)
    api.post("/hives", {"code": "X-1"}, 403)
