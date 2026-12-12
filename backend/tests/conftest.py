import os
import tempfile
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Configure before any app import. Tests never touch a database whose name does not end in "_test".
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://asalari:devpass@127.0.0.1:5440/asalari_test"
)
os.environ.update(
    ENVIRONMENT="test",
    JWT_SECRET="test-secret-test-secret-test-secret-00",
    COOKIE_SECURE="false",
    LOG_LEVEL="ERROR",
    CORS_ORIGINS="[]",
    DOCS_ENABLED="true",
    UPLOAD_DIR=tempfile.mkdtemp(prefix="asalari-test-"),
    EMAIL_BACKEND="disabled",
)

import pytest
from alembic.config import Config
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from alembic import command
from app.core import security
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.modules.users.models import Role, User
from app.seed import seed
from app.shared import clock

BACKEND = Path(__file__).resolve().parents[1]
PASSWORD = "Sinov-Parol-42"


@pytest.fixture(scope="session", autouse=True)
def _schema() -> Iterator[None]:
    url = get_settings().sqlalchemy_url
    assert engine.url.database and engine.url.database.endswith("_test"), "refusing to run on this database"
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.cmd_opts = type("Opts", (), {"x": [f"url={url}"]})()
    command.upgrade(cfg, "head")
    security._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    security._DUMMY_HASH = security._hasher.hash("dummy")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _clean_database(_schema: None) -> None:
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} CASCADE"))
        for sequence in ("customer_no_seq", "receipt_no_seq", "sale_no_seq"):
            connection.execute(text(f"ALTER SEQUENCE {sequence} RESTART"))
    with SessionLocal.begin() as db:
        seed(db)


@pytest.fixture
def db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


@pytest.fixture
def set_now(monkeypatch: pytest.MonkeyPatch) -> Callable[[datetime], None]:
    def apply(value: datetime) -> None:
        fixed = value if value.tzinfo else value.replace(tzinfo=get_settings().tz)
        monkeypatch.setattr(clock, "utcnow", lambda: fixed.astimezone(UTC))

    return apply


class Api:
    """Test client that adds auth and idempotency headers and asserts the expected status."""

    def __init__(self, client: TestClient, token: str) -> None:
        self.client = client
        self.headers = {"Authorization": f"Bearer {token}"}

    def call(self, method: str, path: str, status: int = 200, key: str | None = None, **kwargs: Any) -> Any:
        headers = {**self.headers, "Idempotency-Key": key or uuid.uuid4().hex}
        response = self.client.request(method, f"/api/v1{path}", headers=headers, **kwargs)
        assert response.status_code == status, response.text
        if response.status_code == 204 or not response.content:
            return None
        is_json = response.headers["content-type"].startswith("application/json")
        return response.json() if is_json else response

    def get(self, path: str, status: int = 200, /, **params: Any) -> Any:
        return self.call("GET", path, status, params=params)

    def post(self, path: str, json: Any = None, status: int = 201, key: str | None = None) -> Any:
        return self.call("POST", path, status, key, json=json)

    def put(self, path: str, json: Any, status: int = 200) -> Any:
        return self.call("PUT", path, status, json=json)

    def patch(self, path: str, json: Any, status: int = 200) -> Any:
        return self.call("PATCH", path, status, json=json)

    def delete(self, path: str, status: int = 204) -> Any:
        return self.call("DELETE", path, status)


def code(body: Any) -> str:
    return str(body["error"]["code"])


def make_user(role: str, branch_id: str | None = None, username: str | None = None) -> str:
    username = username or f"{role.lower()}-{uuid.uuid4().hex[:6]}"
    with SessionLocal.begin() as db:
        role_row = db.query(Role).filter_by(code=role).one()
        db.add(
            User(
                username=username,
                full_name=f"Test {role}",
                password_hash=security.hash_password(PASSWORD),
                roles=[role_row],
                branch_id=uuid.UUID(branch_id) if branch_id else None,
            )
        )
    return username


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def login(client: TestClient) -> Callable[..., Api]:
    def apply(role: str, branch_id: str | None = None) -> Api:
        username = make_user(role, branch_id)
        fresh = TestClient(app, raise_server_exceptions=False)
        response = fresh.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return Api(fresh, response.json()["access_token"])

    return apply


@pytest.fixture
def admin(login: Callable[..., Api]) -> Api:
    return login("SUPER_ADMIN")


@dataclass
class Factory:
    """Creates domain objects through the public API."""

    api: Api
    counter: int = 0

    def customer(self, **fields: Any) -> Any:
        self.counter += 1
        body = {
            "full_name": f"Xaridor Raqam{self.counter:03d}",
            "phone": f"+99890{self.counter:07d}",
            **fields,
        }
        return self.api.post("/customers", body)

    def product(self, **fields: Any) -> Any:
        self.counter += 1
        body = {"name": f"Tog' asali {self.counter}", "price": "120000.00", **fields}
        return self.api.post("/products", body)

    def hive(self, **fields: Any) -> Any:
        self.counter += 1
        return self.api.post("/hives", {"code": f"A-{self.counter:03d}", **fields})

    def harvest(self, product_id: str, quantity: str = "20", **fields: Any) -> Any:
        return self.api.post("/harvests", {"product_id": product_id, "quantity": quantity, **fields})

    def stocked_product(self, quantity: str = "50", **fields: Any) -> Any:
        product = self.product(**fields)
        self.harvest(product["id"], quantity)
        return product

    def method(self, code_: str = "CASH") -> str:
        return next(m["id"] for m in self.api.get("/payment-methods") if m["code"] == code_)

    def sell(
        self, product_id: str, quantity: str = "1", paid: str | None = None, status: int = 201, **fields: Any
    ) -> Any:
        body: dict[str, Any] = {"items": [{"product_id": product_id, "quantity": quantity}], **fields}
        if paid:
            body["payment"] = {"method_id": self.method(), "amount": paid}
        return self.api.post("/sales", body, status)

    def branch(self, name: str) -> str:
        return str(self.api.post("/branches", {"name": name})["id"])

    def main_branch(self) -> str:
        return next(b["id"] for b in self.api.get("/branches") if b["name"] == "Asosiy paseka")


@pytest.fixture
def make(admin: Api) -> Factory:
    return Factory(admin)
