"""Starts the API on a freshly wiped *_e2e database. Used only by Playwright."""

import os
import secrets
import tempfile

os.environ["DATABASE_URL"] = os.environ.get(
    "E2E_DATABASE_URL", "postgresql://asalari:devpass@127.0.0.1:5440/asalari_e2e"
)
os.environ.update(
    ENVIRONMENT="test",
    JWT_SECRET=secrets.token_urlsafe(48),
    COOKIE_SECURE="false",
    CORS_ORIGINS="[]",
    LOG_LEVEL="WARNING",
    UPLOAD_DIR=tempfile.mkdtemp(prefix="asalari-e2e-"),
    # Password-reset mail lands here; the E2E test reads the code from it.
    EMAIL_BACKEND="file",
    EMAIL_OUTBOX_DIR=os.environ.get("E2E_OUTBOX", tempfile.mkdtemp(prefix="asalari-e2e-mail-")),
)

import uvicorn
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from app.core.config import BACKEND_DIR
from app.core.database import SessionLocal, engine
from app.core.security import hash_password
from app.modules.users.models import Role, User
from app.seed import seed

ADMIN = ("e2e-admin", "E2e-Parol-2026")
RECEPTION = ("e2e-kassir", "E2e-Parol-2026")
ADMIN_PIN = "4826"


def main() -> None:
    if not (engine.url.database or "").endswith("_e2e"):
        raise SystemExit("Refusing to wipe a database whose name does not end with _e2e")
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")
    with SessionLocal.begin() as db:
        seed(db)
        for (username, password), code in ((ADMIN, "SUPER_ADMIN"), (RECEPTION, "SELLER")):
            role = db.query(Role).filter_by(code=code).one()
            db.add(
                User(
                    username=username,
                    full_name=f"E2E {code.title()}",
                    email="kassir@example.uz" if code == "SELLER" else None,
                    phone="+998901112233" if code == "SELLER" else None,
                    password_hash=hash_password(password),
                    # The admin already has a PIN; the cashier chooses one at first login (tested).
                    pin_hash=hash_password(ADMIN_PIN) if code == "SUPER_ADMIN" else None,
                    roles=[role],
                )
            )
    uvicorn.run(
        "app.main:app", host="127.0.0.1", port=int(os.environ.get("E2E_PORT", "8022")), log_level="warning"
    )


if __name__ == "__main__":
    main()
