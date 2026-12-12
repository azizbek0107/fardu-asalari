from fastapi.testclient import TestClient

from tests.conftest import Api, Factory, code

URL = "/api/v1/public"


def test_info_shows_public_products_without_private_fields(
    client: TestClient, admin: Api, make: Factory
) -> None:
    make.stocked_product("40", name="Paxta asali", price="90000.00", wholesale_price="70000.00")
    make.product(name="Tog' asali", price="150000.00")  # nothing in stock yet
    hidden = make.product(name="Ichki mahsulot", price="1000.00")
    admin.put(f"/products/{hidden['id']}", {"name": "Ichki mahsulot", "price": "1000.00", "is_public": False})
    make.hive()

    body = client.get(f"{URL}/info").json()
    assert body["farm_name"] == "AsalAri Pro" and body["apiaries"] == 1 and body["colonies"] == 1
    assert [(p["name"], p["in_stock"]) for p in body["products"]] == [
        ("Paxta asali", True),
        ("Tog' asali", False),
    ]
    text = str(body)
    # Exact stock, wholesale prices and anything about staff or customers stay private.
    assert "40" not in text.replace("90000", "") and "70000" not in text
    assert "wholesale" not in text and "stock" not in text.replace("in_stock", "")


def test_order_request_reaches_staff_once_per_phone_per_day(client: TestClient, admin: Api) -> None:
    form = {"name": "  Dilshod   R. ", "phone": "90 123 45 67", "product": "Tog' asali", "quantity": "3 kg"}
    first = client.post(f"{URL}/order-requests", json=form)
    again = client.post(f"{URL}/order-requests", json={**form, "phone": "+998 90 123-45-67"})

    assert first.status_code == again.status_code == 202
    items = [n for n in admin.get("/notifications")["items"] if n["type"] == "ORDER_REQUEST"]
    assert len(items) == 1
    assert items[0]["title"] == "Saytdan buyurtma: Dilshod R."
    assert "+998 90 123 45 67" in items[0]["body"] and "3 kg" in items[0]["body"]


def test_order_request_rejects_a_bad_phone_and_ignores_bots(client: TestClient, admin: Api) -> None:
    bad = client.post(f"{URL}/order-requests", json={"name": "Ali", "phone": "12345"})
    bot = client.post(f"{URL}/order-requests", json={"name": "Bot", "phone": "901112233", "website": "x"})

    assert bad.status_code == 422
    assert bot.status_code == 202
    assert not [n for n in admin.get("/notifications")["items"] if n["type"] == "ORDER_REQUEST"]


def test_order_requests_are_rate_limited(client: TestClient) -> None:
    for i in range(5):
        response = client.post(f"{URL}/order-requests", json={"name": "Xaridor", "phone": f"90111000{i}"})
        assert response.status_code == 202
    blocked = client.post(f"{URL}/order-requests", json={"name": "Xaridor", "phone": "901110009"})
    assert blocked.status_code == 429
    assert code(blocked.json()) == "too_many_requests"
