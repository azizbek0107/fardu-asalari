import email
import re
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.modules.users.models import User
from app.shared import clock
from tests.conftest import PASSWORD, Api, code, make_user

URL = "/api/v1/auth/password-reset"
EMAIL, PHONE = "Kassir@Example.uz", "+998901112233"


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    settings = get_settings()
    monkeypatch.setattr(settings, "email_backend", "file")
    monkeypatch.setattr(settings, "email_outbox_dir", tmp_path)
    yield tmp_path


@pytest.fixture
def user() -> str:
    username = make_user("SELLER")
    with SessionLocal.begin() as db:
        row = db.query(User).filter_by(username=username).one()
        row.email, row.phone = EMAIL, PHONE
    return username


def request_code(
    client: TestClient, email_: str = "kassir@example.uz", phone: str = "90 111 22 33"
) -> object:
    return client.post(f"{URL}/request-code", json={"email": email_, "phone": phone})


def sent_codes(outbox: Path) -> list[str]:
    codes = []
    for path in sorted(outbox.glob("*.eml")):
        message = email.message_from_bytes(path.read_bytes())
        body = message.get_payload(decode=True).decode()
        codes.append(re.search(r"kodi: (\d{6})", body).group(1))  # type: ignore[union-attr]
    return codes


def confirm(client: TestClient, code_: str, password: str = "Yangi-Parol-2026") -> object:
    return client.post(
        f"{URL}/confirm-code",
        json={
            "email": "KASSIR@example.uz",
            "phone": "+998901112233",
            "code": code_,
            "new_password": password,
        },
    )


def test_full_flow(client: TestClient, outbox: Path, user: str) -> None:
    old = client.post("/api/v1/auth/login", json={"username": user, "password": PASSWORD}).json()[
        "access_token"
    ]
    response = request_code(client)
    assert response.status_code == 202
    [sent] = sent_codes(outbox)
    message = email.message_from_bytes(next(outbox.glob("*.eml")).read_bytes())
    assert message["To"] == EMAIL and sent in message["Subject"]
    assert confirm(client, sent).status_code == 204
    # Signs in with the new password; old sessions are closed; the code is single-use.
    assert (
        client.post("/api/v1/auth/login", json={"username": user, "password": "Yangi-Parol-2026"}).status_code
        == 200
    )
    Api(TestClient(app), old).get("/auth/me", 401)
    assert code(confirm(client, sent, "Boshqa-Parol-2027").json()) == "invalid_reset_code"


def test_answer_does_not_reveal_accounts(client: TestClient, outbox: Path, user: str) -> None:
    known = request_code(client)
    wrong_phone = request_code(client, phone="+998909999999")
    unknown = request_code(client, email_="nobody@example.uz")
    assert known.status_code == wrong_phone.status_code == unknown.status_code == 202
    assert known.json() == wrong_phone.json() == unknown.json()
    assert len(sent_codes(outbox)) == 1  # only the real, fully matching account gets mail


def test_wrong_code_attempts_are_limited(client: TestClient, outbox: Path, user: str) -> None:
    request_code(client)
    [sent] = sent_codes(outbox)
    wrong = "000000" if sent != "000000" else "111111"
    for left in (4, 3, 2, 1):
        assert f"Yana {left} ta" in confirm(client, wrong).json()["error"]["message"]
    assert code(confirm(client, wrong).json()) == "reset_code_exhausted"
    # Even the right code is dead now.
    assert code(confirm(client, sent).json()) == "invalid_reset_code"


def test_code_expires(client: TestClient, outbox: Path, user: str, monkeypatch: pytest.MonkeyPatch) -> None:
    request_code(client)
    [sent] = sent_codes(outbox)
    real = clock.utcnow
    monkeypatch.setattr(clock, "utcnow", lambda: real() + timedelta(minutes=16))
    assert code(confirm(client, sent).json()) == "invalid_reset_code"


def test_new_code_replaces_old_one(client: TestClient, outbox: Path, user: str) -> None:
    request_code(client)
    request_code(client)
    first, second = sent_codes(outbox)
    if first != second:
        assert code(confirm(client, first).json()) == "invalid_reset_code"
    assert confirm(client, second).status_code == 204


def test_requests_are_rate_limited(client: TestClient, outbox: Path, user: str) -> None:
    for _ in range(3):
        assert request_code(client).status_code == 202
    blocked = request_code(client)
    assert blocked.status_code == 429 and blocked.headers["retry-after"]
    for i in range(7):
        request_code(client, email_=f"spray{i}@example.uz")
    assert request_code(client, email_="other@example.uz").status_code == 429


def test_weak_password_keeps_the_code(client: TestClient, outbox: Path, user: str) -> None:
    request_code(client)
    [sent] = sent_codes(outbox)
    assert code(confirm(client, sent, "123").json()) in ("validation_error", "weak_password")
    assert confirm(client, sent).status_code == 204


def test_inactive_user_gets_no_code(client: TestClient, outbox: Path, user: str) -> None:
    with SessionLocal.begin() as db:
        db.query(User).filter_by(username=user).one().is_active = False
    assert request_code(client).status_code == 202
    assert sent_codes(outbox) == []


@pytest.mark.parametrize("body", [{"email": "x", "phone": PHONE}, {"email": EMAIL, "phone": "12"}])
def test_invalid_input(client: TestClient, outbox: Path, body: dict[str, str]) -> None:
    assert client.post(f"{URL}/request-code", json=body).status_code == 422


def test_disabled_email(client: TestClient, user: str) -> None:
    response = request_code(client)
    assert response.status_code == 503 and code(response.json()) == "email_disabled"


def test_smtp_settings_are_validated() -> None:
    from app.core.config import Settings

    base = {"database_url": "postgresql://u:p@h/d", "jwt_secret": "x" * 32}
    with pytest.raises(ValueError):
        Settings(**base, email_backend="smtp")
    with pytest.raises(ValueError):
        Settings(**base, environment="production", email_backend="file")
