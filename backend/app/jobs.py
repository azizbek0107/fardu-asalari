"""Background jobs. Each one is idempotent, so running it twice or late is harmless."""

import logging
from collections.abc import Callable
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.auth.models import AuthSession, LoginAttempt, PasswordResetToken
from app.modules.notifications.service import generate_notifications
from app.shared import clock

logger = logging.getLogger(__name__)
LOCK_ID = 7_341_101
RETENTION = timedelta(days=30)


def purge_auth_data(db: Session) -> int:
    limit = clock.utcnow() - RETENTION
    total = 0
    for stmt in (
        delete(LoginAttempt).where(LoginAttempt.created_at < limit),
        delete(AuthSession).where(AuthSession.expires_at < limit),
        delete(PasswordResetToken).where(PasswordResetToken.expires_at < limit),
    ):
        total += int(getattr(db.execute(stmt), "rowcount", 0))
    return total


JOBS: tuple[Callable[[Session], int], ...] = (
    generate_notifications,
    purge_auth_data,
)


def run_all() -> dict[str, int | None]:
    """Run every job once; None marks a failed job. Skips when another worker holds the lock."""
    results: dict[str, int | None] = {}
    for job in JOBS:
        name = job.__name__
        try:
            with SessionLocal.begin() as db:
                if not db.scalar(select(func.pg_try_advisory_xact_lock(LOCK_ID))):
                    logger.info("another worker is running", extra={"job": name})
                    continue
                results[name] = job(db)
        except Exception:
            # One failing job must not stop the others; the next cycle retries it.
            logger.exception("job failed", extra={"job": name})
            results[name] = None
    logger.info("jobs finished", extra={"results": results})
    return results
