from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from tests.conftest import Api, Factory, code


def test_sale_takes_stock_and_payment(admin: Api, make: Factory) -> None:
    honey = make.stocked_product("30", price="120000.00")
    wax = make.stocked_product("5", name="Mum", category="WAX", price="80000.00")
    sale = admin.post(
        "/sales",
        {
            "items": [
                {"product_id": honey["id"], "quantity": "2.5"},
                {"product_id": wax["id"], "quantity": "1"},
            ],
            "payment": {"method_id": make.method(), "amount": "380000.00"},
        },
    )
    assert sale["sale_no"] == 1 and sale["subtotal"] == "380000.00" and sale["balance"] == "0.00"
    assert [i["line_total"] for i in sale["items"]] == ["300000.00", "80000.00"]
    assert admin.get(f"/products/{honey['id']}")["stock"] == "27.500"
    moves = admin.get(f"/products/{honey['id']}/movements")["items"]
    assert [m["type"] for m in moves] == ["SALE", "HARVEST"]
    assert admin.get("/payments", sale_id=sale["id"])["total"] == 1


def test_not_enough_stock(admin: Api, make: Factory) -> None:
    honey = make.stocked_product("2")
    assert code(make.sell(honey["id"], "3", paid="360000.00", status=422)) == "not_enough_stock"
    assert admin.get(f"/products/{honey['id']}")["stock"] == "2.000"


def test_credit_rules(admin: Api, make: Factory) -> None:
    honey = make.stocked_product()
    assert code(make.sell(honey["id"], status=422)) == "credit_needs_customer"
    customer = make.customer()
    sale = make.sell(honey["id"], "2", customer_id=customer["id"], paid="100000.00")
    assert sale["balance"] == "140000.00"
    assert admin.get(f"/customers/{customer['id']}")["debt"] == "140000.00"
    assert admin.get("/customers", has_debt=True)["total"] == 1
    admin.patch(f"/customers/{customer['id']}", {"status": "BLOCKED"})
    assert code(make.sell(honey["id"], customer_id=customer["id"], status=422)) == "customer_blocked"
    assert code(admin.delete(f"/customers/{customer['id']}", 422)) == "customer_has_debt"


def test_wholesale_price_and_discount_permission(admin: Api, make: Factory, login: Any) -> None:
    honey = make.stocked_product(price="120000.00", wholesale_price="100000.00")
    shop = make.customer(kind="SHOP")
    sale = make.sell(honey["id"], "10", customer_id=shop["id"], paid="1000000.00")
    assert sale["items"][0]["unit_price"] == "100000.00"

    seller = login("SELLER")
    body = {"items": [{"product_id": honey["id"], "quantity": "1"}], "discount": "5000.00",
            "payment": {"method_id": make.method(), "amount": "115000.00"}}  # fmt: skip
    assert code(seller.post("/sales", body, 422)) == "discount_forbidden"
    cheap = {"items": [{"product_id": honey["id"], "quantity": "1", "unit_price": "90000.00"}]}
    assert code(seller.post("/sales", cheap, 422)) == "discount_forbidden"
    assert admin.post("/sales", body)["total"] == "115000.00"


def test_cancel_returns_stock_only_after_refund(admin: Api, make: Factory) -> None:
    honey = make.stocked_product("10")
    sale = make.sell(honey["id"], "4", paid="480000.00")
    url = f"/sales/{sale['id']}/cancel"
    assert code(admin.post(url, {"reason": "qaytarildi"}, 422)) == "sale_has_payments"
    payment = admin.get("/payments", sale_id=sale["id"])["items"][0]
    admin.post(f"/payments/{payment['id']}/refund", {"amount": "480000.00", "reason": "qaytarildi"})
    cancelled = admin.post(url, {"reason": "qaytarildi"}, 200)
    assert cancelled["status"] == "CANCELLED" and cancelled["balance"] == "0.00"
    assert admin.get(f"/products/{honey['id']}")["stock"] == "10.000"
    assert code(admin.post(url, {"reason": "yana"}, 422)) == "already_cancelled"


def test_same_key_sells_once(admin: Api, make: Factory) -> None:
    honey = make.stocked_product("10")
    body = {"items": [{"product_id": honey["id"], "quantity": "1"}],
            "payment": {"method_id": make.method(), "amount": "120000.00"}}  # fmt: skip
    first = admin.post("/sales", body, key="sale-key-001")
    assert admin.post("/sales", body, key="sale-key-001")["id"] == first["id"]
    assert admin.get(f"/products/{honey['id']}")["stock"] == "9.000"


def test_parallel_sales_never_oversell(admin: Api, make: Factory) -> None:
    honey = make.stocked_product("5")
    body = {"items": [{"product_id": honey["id"], "quantity": "2"}],
            "payment": {"method_id": make.method(), "amount": "240000.00"}}  # fmt: skip

    def attempt(n: int) -> int:
        headers = {**admin.headers, "Idempotency-Key": f"sale-par-{n:06d}"}
        return admin.client.post("/api/v1/sales", headers=headers, json=body).status_code

    with ThreadPoolExecutor(6) as pool:
        assert sorted(pool.map(attempt, range(6))) == [201, 201] + [422] * 4
    assert admin.get(f"/products/{honey['id']}")["stock"] == "1.000"


def test_stock_adjustment_and_low_stock(admin: Api, make: Factory) -> None:
    honey = make.stocked_product("10", min_stock="3")
    admin.post(f"/products/{honey['id']}/stock", {"type": "SALE", "quantity": "1"}, 422)
    counted = admin.post(
        f"/products/{honey['id']}/stock", {"type": "ADJUSTMENT", "quantity": "9.5", "note": "tortildi"}
    )
    assert counted["stock"] == "9.500"
    low = admin.post(
        f"/products/{honey['id']}/stock", {"type": "WRITE_OFF", "quantity": "7", "note": "kristallandi"}
    )
    assert low["is_low"]
    assert "LOW_STOCK" in {n["type"] for n in admin.get("/notifications")["items"]}


def test_product_archive_keeps_history(admin: Api, make: Factory) -> None:
    unused = make.product()
    assert admin.call("DELETE", f"/products/{unused['id']}") == {"deleted": True, "archived": False}
    used = make.stocked_product()
    assert admin.call("DELETE", f"/products/{used['id']}") == {"deleted": False, "archived": True}
    assert code(make.sell(used["id"], paid="120000.00", status=422)) == "product_inactive"


@pytest.mark.parametrize("sql", ["UPDATE product_movements SET delta = 1", "DELETE FROM product_movements"])
def test_database_refuses_to_change_stock_ledger(make: Factory, db: Session, sql: str) -> None:
    make.stocked_product()
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(sql))


def test_debt_reminders(admin: Api, make: Factory) -> None:
    honey = make.stocked_product()
    customer = make.customer(full_name="Aziz Karimov")
    make.sell(honey["id"], "1", customer_id=customer["id"])
    reminder = admin.get("/notifications/reminders")["items"][0]
    assert "120 000" in reminder["suggested_message"] and reminder["customer"]["id"] == customer["id"]
    admin.post(f"/notifications/reminders/{customer['id']}", {"message": "Telefon qilindi"}, 204)
    assert admin.get("/notifications/reminders")["items"][0]["last_reminded_at"] is not None


def test_product_with_opening_stock(admin: Api, make: Factory) -> None:
    product = make.product(stock="25.5")
    assert product["stock"] == "25.500"
    moves = admin.get(f"/products/{product['id']}/movements")["items"]
    assert [(m["type"], m["delta"], m["note"]) for m in moves] == [
        ("ADJUSTMENT", "25.500", "Boshlang'ich qoldiq")
    ]
    body = {"name": product["name"], "price": "120000.00"}
    assert admin.put(f"/products/{product['id']}", body)["stock"] == "25.500"  # no stock: unchanged
    assert admin.put(f"/products/{product['id']}", {**body, "stock": "20"})["stock"] == "20.000"
    moves = admin.get(f"/products/{product['id']}/movements")["items"]
    assert moves[0]["delta"] == "-5.500" and len(moves) == 2
    admin.put(f"/products/{product['id']}", {**body, "stock": "-1"}, 422)
