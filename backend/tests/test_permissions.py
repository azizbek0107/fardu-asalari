import re
from collections.abc import Callable

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.core.permissions import DEFAULT_ROLES, P
from app.main import app
from tests.conftest import Api, Factory, code, make_user

PUBLIC = {
    "/health",
    "/health/ready",
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/auth/logout",
    "/api/v1/auth/password-reset/confirm",
    "/api/v1/auth/password-reset/request-code",
    "/api/v1/auth/password-reset/confirm-code",
    # The farm's website: public data only (tests/test_public.py checks nothing private leaks).
    "/api/v1/public/info",
    "/api/v1/public/order-requests",
}


def operations() -> list[tuple[str, str]]:
    paths = app.openapi()["paths"]
    return [(m.upper(), path) for path, methods in paths.items() for m in methods if path not in PUBLIC]


@pytest.mark.parametrize(("method", "path"), operations())
def test_every_endpoint_requires_authentication(client: TestClient, method: str, path: str) -> None:
    url = re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)
    assert client.request(method, url, json={}).status_code == 401


def test_openapi_lists_all_routes() -> None:
    """Guards the test above: a route hidden from the schema would escape it."""
    hidden = [r.path for r in app.routes if isinstance(r, APIRoute) and not r.include_in_schema]
    assert hidden == []


ZERO = "00000000-0000-0000-0000-000000000000"


@pytest.mark.parametrize(
    ("role", "method", "path", "allowed"),
    [
        ("SELLER", "GET", "/customers", True),
        ("SELLER", "POST", "/sales", True),
        ("SELLER", "DELETE", f"/customers/{ZERO}", False),
        ("SELLER", "POST", f"/sales/{ZERO}/cancel", False),
        ("SELLER", "POST", f"/payments/{ZERO}/refund", False),
        ("SELLER", "GET", "/reports/financial", False),
        ("SELLER", "GET", "/hives", False),
        ("SELLER", "POST", "/inspections", False),
        ("SELLER", "POST", "/products", False),
        ("SELLER", "GET", "/users", False),
        ("SELLER", "PUT", "/settings", False),
        ("BEEKEEPER", "GET", "/hives", True),
        ("BEEKEEPER", "POST", "/inspections", True),
        ("BEEKEEPER", "POST", "/treatments", True),
        ("BEEKEEPER", "POST", "/harvests", True),
        ("BEEKEEPER", "GET", "/sales", False),
        ("BEEKEEPER", "GET", "/payments", False),
        ("BEEKEEPER", "GET", "/customers", False),
        ("BEEKEEPER", "POST", f"/hives/{ZERO}/status", True),
        ("ACCOUNTANT", "GET", "/payments", True),
        ("ACCOUNTANT", "POST", "/payments", False),
        ("ACCOUNTANT", "POST", "/customers", False),
        ("ACCOUNTANT", "POST", "/harvests", False),
        ("ACCOUNTANT", "GET", "/users", False),
        ("MANAGER", "GET", "/employees", True),
        ("MANAGER", "GET", "/users", False),
        ("MANAGER", "POST", "/branches", False),
        ("ADMIN", "GET", "/users", True),
        ("ADMIN", "POST", "/branches", False),
        ("ADMIN", "GET", "/audit-logs", True),
    ],
)
def test_role_matrix(login: Callable[..., Api], role: str, method: str, path: str, allowed: bool) -> None:
    api = login(role)
    response = api.client.request(
        method, f"/api/v1{path}", headers={**api.headers, "Idempotency-Key": "k" * 10}, json={}
    )
    if allowed:
        assert response.status_code not in (401, 403)
    else:
        assert response.status_code == 403, response.text


def test_super_admin_has_everything() -> None:
    assert DEFAULT_ROLES["SUPER_ADMIN"][1] == set(P)


def test_admin_cannot_escalate(login: Callable[..., Api], admin: Api) -> None:
    api = login("ADMIN")
    roles = {r["code"]: r["id"] for r in admin.get("/roles")}
    body = {"username": "evil", "full_name": "Evil", "password": "Yomon-Parol-11"}
    denied = api.post("/users", {**body, "role_ids": [roles["SUPER_ADMIN"]]}, 403)
    assert code(denied) == "privilege_escalation"
    assert (
        code(api.post("/roles", {"code": "EVIL", "name": "Evil", "permissions": ["branches.manage"]}, 403))
        == "privilege_escalation"
    )
    # Nor take over, reset or disable a stronger account.
    boss = make_user("SUPER_ADMIN")
    boss_id = next(u["id"] for u in admin.get("/users", page_size=100)["items"] if u["username"] == boss)
    api.post(f"/users/{boss_id}/password-reset", status=403)
    api.patch(f"/users/{boss_id}", {"is_active": False}, 403)
    api.patch(f"/roles/{roles['SUPER_ADMIN']}", {"permissions": []}, 422)


def test_cannot_change_own_role_or_lock_self_out(admin: Api) -> None:
    me = admin.get("/auth/me")["id"]
    assert code(admin.patch(f"/users/{me}", {"is_active": False}, 422)) == "self_change"
    roles = {r["code"]: r["id"] for r in admin.get("/roles")}
    assert code(admin.patch(f"/users/{me}", {"role_ids": [roles["ADMIN"]]}, 422)) == "self_change"


def test_custom_role_lifecycle(admin: Api, client: TestClient) -> None:
    role = admin.post("/roles", {"code": "HELPER", "name": "Yordamchi", "permissions": ["hives.read"]})
    username = make_user("HELPER")
    login = client.post("/api/v1/auth/login", json={"username": username, "password": "Sinov-Parol-42"})
    api = Api(client, login.json()["access_token"])
    api.get("/hives")
    api.get("/customers", 403)
    # Takes effect immediately, without a new login.
    admin.patch(f"/roles/{role['id']}", {"permissions": ["customers.read"]})
    api.get("/customers")
    api.get("/hives", 403)
    assert code(admin.call("DELETE", f"/roles/{role['id']}", 409)) == "role_in_use"


def test_apiary_bound_staff_see_only_their_apiary(
    login: Callable[..., Api], admin: Api, make: Factory
) -> None:
    product = make.stocked_product()  # harvested while the farm has a single apiary
    main, second = make.main_branch(), make.branch("Tog'dagi paseka")
    make.sell(product["id"], "1", "120000.00", branch_id=second)
    payment = admin.get("/payments")["items"][0]
    assert payment["branch_id"] == second
    far_hive = make.hive(branch_id=second)

    other = login("MANAGER", main)
    assert other.get("/payments")["total"] == 0
    other.get(f"/payments/{payment['id']}", 404)
    other.get("/payments", 403, branch_id=second)
    other.post(f"/payments/{payment['id']}/refund", {"amount": "1.00", "reason": "sinov"}, 404)
    assert other.get("/reports/financial", date_from="2026-01-01", date_to="2026-01-02")["summary"]
    # Hives of another apiary are invisible; customers and products are shared by the whole farm.
    assert other.get("/hives")["total"] == 0
    other.get(f"/hives/{far_hive['id']}", 404)
    assert other.get("/products")[0]["id"] == product["id"]
    # New records always land in the employee's own apiary.
    other.post("/hives", {"code": "B-1", "branch_id": second}, 403)
    assert other.post("/hives", {"code": "B-1"})["branch_id"] == main


def test_discount_needs_permission(login: Callable[..., Api], make: Factory) -> None:
    api = login("SELLER")
    product = make.stocked_product()
    body = {"items": [{"product_id": product["id"], "quantity": "1"}], "discount": "1000.00",
            "payment": {"method_id": make.method(), "amount": "119000.00"}}  # fmt: skip
    api.post("/sales", body, 422)
    api.post("/sales", {**body, "discount": "0", "payment": {**body["payment"], "amount": "120000.00"}})


def test_seller_dashboard_hides_profit(login: Callable[..., Api]) -> None:
    data = login("SELLER").get("/dashboard")
    assert data["month_profit"] is None and data["month_expenses"] is None
    assert data["today_revenue"] == "0"
