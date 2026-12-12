from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.core import security
from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.main import app
from app.modules.auth.models import AuthSession
from app.modules.auth.service import ROTATION_GRACE
from app.modules.users.models import User
from app.shared import clock
from tests.conftest import PASSWORD, Api, code, make_user

XHR = {"X-Requested-With": "XMLHttpRequest"}


def do_login(client: TestClient, username: str, password: str = PASSWORD) -> object:
    return client.post("/api/v1/auth/login", json={"username": username, "password": password})


def test_login_sets_httponly_cookie_and_me_works(client: TestClient) -> None:
    username = make_user("ADMIN", username="boss")
    response = do_login(client, username.upper())
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/api/v1/auth" in cookie
    api = Api(client, response.json()["access_token"])
    me = api.get("/auth/me")
    assert me["username"] == "boss" and "customers.read" in me["permissions"]


def test_password_is_hashed_with_argon2() -> None:
    username = make_user("ADMIN")
    with SessionLocal() as db:
        stored = db.query(User).filter_by(username=username).one().password_hash
    assert stored.startswith("$argon2id$") and PASSWORD not in stored


def test_wrong_password_and_unknown_user_look_identical(client: TestClient) -> None:
    username = make_user("ADMIN")
    a, b = do_login(client, username, "wrong-password"), do_login(client, "nobody", "wrong-password")
    assert a.status_code == b.status_code == 401
    assert a.json()["error"]["message"] == b.json()["error"]["message"]


def test_brute_force_is_blocked_even_with_right_password(client: TestClient) -> None:
    username = make_user("ADMIN")
    for _ in range(5):
        assert do_login(client, username, "wrong").status_code == 401
    blocked = do_login(client, username)
    assert blocked.status_code == 429 and blocked.headers["retry-after"]


def test_password_spray_from_one_ip_is_blocked(client: TestClient) -> None:
    for i in range(30):
        assert do_login(client, f"user{i}", "wrong").status_code == 401
    assert do_login(client, "user99", "wrong").status_code == 429


def test_inactive_user_cannot_login_and_existing_token_dies(client: TestClient, admin: Api) -> None:
    username = make_user("SELLER")
    token = do_login(client, username).json()["access_token"]
    user_id = next(u["id"] for u in admin.get("/users")["items"] if u["username"] == username)
    admin.patch(f"/users/{user_id}", {"is_active": False})
    Api(client, token).get("/auth/me", 401)
    assert do_login(client, username).status_code == 401


def test_refresh_rotates_and_reuse_kills_the_session(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    access = do_login(client, make_user("ADMIN")).json()["access_token"]
    stolen = client.cookies["sz_refresh"]
    assert client.post("/api/v1/auth/refresh", headers=XHR).status_code == 200
    assert client.cookies["sz_refresh"] != stolen

    # Immediately after rotation: refused, session survives (parallel tab).
    other = TestClient(app, cookies={"sz_refresh": stolen})
    assert other.post("/api/v1/auth/refresh", headers=XHR).status_code == 401
    Api(client, access).get("/auth/me")

    # Later it can only be theft: everything of this session is revoked.
    real = clock.utcnow
    monkeypatch.setattr(clock, "utcnow", lambda: real() + ROTATION_GRACE + timedelta(seconds=1))
    assert other.post("/api/v1/auth/refresh", headers=XHR).status_code == 401
    assert client.post("/api/v1/auth/refresh", headers=XHR).status_code == 401
    Api(client, access).get("/auth/me", 401)


def test_refresh_requires_csrf_header(client: TestClient) -> None:
    do_login(client, make_user("ADMIN"))
    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 403 and code(response.json()) == "csrf"


def test_session_expiry(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    access = do_login(client, make_user("ADMIN")).json()["access_token"]
    real = clock.utcnow
    monkeypatch.setattr(clock, "utcnow", lambda: real() + timedelta(days=15))
    Api(client, access).get("/auth/me", 401)
    assert client.post("/api/v1/auth/refresh", headers=XHR).status_code == 401


def test_logout_revokes_access_token(client: TestClient) -> None:
    access = do_login(client, make_user("ADMIN")).json()["access_token"]
    assert client.post("/api/v1/auth/logout", headers=XHR).status_code == 204
    Api(client, access).get("/auth/me", 401)


@pytest.mark.parametrize("token", ["", "garbage", "a.b.c"])
def test_invalid_tokens(client: TestClient, token: str) -> None:
    assert client.get("/api/v1/customers", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_forged_tokens_are_rejected(client: TestClient) -> None:
    import jwt

    username = make_user("ADMIN")
    do_login(client, username)
    with SessionLocal() as db:
        session = db.query(AuthSession).one()
    base = {
        "sub": str(session.user_id),
        "sid": str(session.id),
        "iss": security.ISSUER,
        "typ": "access",
        "iat": clock.utcnow(),
        "exp": clock.utcnow() + timedelta(minutes=5),
    }
    secret = get_settings().jwt_secret.get_secret_value()
    good = jwt.encode(base, secret, "HS256")
    Api(client, good).get("/auth/me")
    for bad in (
        jwt.encode(base, "another-secret-another-secret-000000", "HS256"),
        jwt.encode(base, None, "none"),
        jwt.encode({**base, "exp": clock.utcnow() - timedelta(seconds=1)}, secret, "HS256"),
        jwt.encode({**base, "iss": "x"}, secret, "HS256"),
        jwt.encode({**base, "typ": "refresh"}, secret, "HS256"),
        jwt.encode({k: v for k, v in base.items() if k != "exp"}, secret, "HS256"),
    ):
        Api(client, bad).get("/auth/me", 401)


def test_change_password_revokes_other_sessions(client: TestClient) -> None:
    username = make_user("ADMIN")
    other = TestClient(app)
    other_token = do_login(other, username).json()["access_token"]
    api = Api(client, do_login(client, username).json()["access_token"])
    body = {"current_password": "bad", "new_password": "Yangi-Parol-2026"}
    assert code(api.post("/auth/change-password", body, 422)) == "invalid_password"
    body["current_password"] = PASSWORD
    assert code(api.post("/auth/change-password", {**body, "new_password": "short"}, 422)) == "weak_password"
    api.post("/auth/change-password", body, 204)
    api.get("/auth/me")
    Api(other, other_token).get("/auth/me", 401)
    assert do_login(TestClient(app), username, "Yangi-Parol-2026").status_code == 200


def test_new_user_must_change_password(client: TestClient, admin: Api) -> None:
    role = next(r["id"] for r in admin.get("/roles") if r["code"] == "SELLER")
    admin.post(
        "/users",
        {"username": "kassir1", "full_name": "Kassir", "password": "Vaqtincha-77x", "role_ids": [role]},
    )
    api = Api(client, do_login(client, "kassir1", "Vaqtincha-77x").json()["access_token"])
    assert code(api.get("/customers", 403)) == "password_change_required"
    api.post(
        "/auth/change-password",
        {"current_password": "Vaqtincha-77x", "new_password": "Doimiy-Parol-88"},
        204,
    )
    api.get("/customers")


def test_password_reset_flow(client: TestClient, admin: Api) -> None:
    username = make_user("BEEKEEPER")
    old = Api(client, do_login(client, username).json()["access_token"])
    user_id = next(u["id"] for u in admin.get("/users")["items"] if u["username"] == username)
    token = admin.post(f"/users/{user_id}/password-reset")["token"]
    confirm = "/api/v1/auth/password-reset/confirm"
    weak = client.post(confirm, json={"token": token, "new_password": "123"})
    assert weak.status_code == 422
    assert client.post(confirm, json={"token": token, "new_password": "Tiklangan-99x"}).status_code == 204
    again = client.post(confirm, json={"token": token, "new_password": "Boshqa-Parol-1"})
    assert code(again.json()) == "invalid_reset_token"
    old.get("/auth/me", 401)
    assert do_login(TestClient(app), username, "Tiklangan-99x").status_code == 200


def test_reset_token_expires(client: TestClient, admin: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    username = make_user("BEEKEEPER")
    user_id = next(u["id"] for u in admin.get("/users")["items"] if u["username"] == username)
    token = admin.post(f"/users/{user_id}/password-reset")["token"]
    real = clock.utcnow
    monkeypatch.setattr(clock, "utcnow", lambda: real() + timedelta(hours=2))
    response = client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": token, "new_password": "Tiklangan-99x"}
    )
    assert response.status_code == 422


def test_own_sessions_can_be_revoked(client: TestClient) -> None:
    username = make_user("ADMIN")
    other = TestClient(app)
    other_token = do_login(other, username).json()["access_token"]
    api = Api(client, do_login(client, username).json()["access_token"])
    sessions = api.get("/auth/sessions")
    assert len(sessions) == 2
    target = next(s["id"] for s in sessions if not s["is_current"])
    api.delete(f"/auth/sessions/{target}")
    Api(other, other_token).get("/auth/me", 401)


def test_validation_error_never_echoes_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"username": "x", "password": "TopSecret123", "extra": "TopSecret123"}
    )
    assert response.status_code == 422 and "TopSecret123" not in response.text


def test_settings_reject_unsafe_configuration() -> None:
    base = {"database_url": "postgresql://u:p@h/d", "jwt_secret": "x" * 32}
    with pytest.raises(ValueError):
        Settings(**{**base, "jwt_secret": "short"})
    with pytest.raises(ValueError):
        Settings(**base, cors_origins=["*"])
    with pytest.raises(ValueError):
        Settings(**base, environment="production", cookie_secure=False)
