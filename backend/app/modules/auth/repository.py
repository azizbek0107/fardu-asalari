import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.modules.auth.models import (
    AuthSession,
    LoginAttempt,
    PasswordResetCode,
    PasswordResetToken,
    RefreshToken,
)
from app.modules.users.models import User


class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def serialize_logins(self, username: str) -> None:
        """Parallel guesses for one account are processed one by one, so the limit cannot be outrun."""
        self.db.execute(select(func.pg_advisory_xact_lock(func.hashtext("login:" + username))))

    def user_by_username(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username))

    def failures(self, since: datetime, *, username: str | None = None, ip: str | None = None) -> int:
        stmt = select(func.count()).where(LoginAttempt.created_at >= since, LoginAttempt.success.is_(False))
        if username is not None:
            stmt = stmt.where(LoginAttempt.username == username)
        if ip is not None:
            stmt = stmt.where(LoginAttempt.ip == ip)
        return self.db.scalar(stmt) or 0

    def attempts(
        self, since: datetime, *, username: str | None = None, ip: str | None = None, prefix: str = ""
    ) -> int:
        """All attempts since a moment: by key, by IP, or by IP within a key prefix."""
        stmt = select(func.count()).where(LoginAttempt.created_at >= since)
        if username is not None:
            stmt = stmt.where(LoginAttempt.username == username)
        if ip is not None:
            stmt = stmt.where(LoginAttempt.ip == ip)
        if prefix:
            stmt = stmt.where(LoginAttempt.username.startswith(prefix))
        return self.db.scalar(stmt) or 0

    def last_success(self, username: str, ip: str) -> datetime | None:
        return self.db.scalar(
            select(func.max(LoginAttempt.created_at)).where(
                LoginAttempt.username == username, LoginAttempt.ip == ip, LoginAttempt.success
            )
        )

    def refresh_token_for_update(self, token_hash: str) -> RefreshToken | None:
        return self.db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
        )

    def active_sessions(self, user_id: uuid.UUID, now: datetime) -> list[AuthSession]:
        return list(
            self.db.scalars(
                select(AuthSession)
                .where(
                    AuthSession.user_id == user_id,
                    AuthSession.revoked_at.is_(None),
                    AuthSession.expires_at > now,
                )
                .order_by(AuthSession.last_used_at.desc())
            )
        )

    def revoke_user_sessions(
        self, user_id: uuid.UUID, now: datetime, reason: str, *, keep: uuid.UUID | None = None
    ) -> None:
        stmt = update(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        if keep is not None:
            stmt = stmt.where(AuthSession.id != keep)
        self.db.execute(stmt.values(revoked_at=now, revoke_reason=reason))

    def reset_token_for_update(self, token_hash: str) -> PasswordResetToken | None:
        return self.db.scalar(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash).with_for_update()
        )

    def users_by_contact(self, email: str, phone: str) -> list[User]:
        """Active users whose email AND phone match; both must be right."""
        return list(
            self.db.scalars(
                select(User)
                .where(func.lower(User.email) == email.lower(), User.phone == phone, User.is_active)
                .order_by(User.created_at)
            )
        )

    def open_reset_code(self, user_id: uuid.UUID, now: datetime) -> PasswordResetCode | None:
        return self.db.scalar(
            select(PasswordResetCode)
            .where(
                PasswordResetCode.user_id == user_id,
                PasswordResetCode.used_at.is_(None),
                PasswordResetCode.expires_at > now,
            )
            .order_by(PasswordResetCode.created_at.desc())
            .limit(1)
            .with_for_update()
        )

    def close_reset_codes(self, user_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(PasswordResetCode)
            .where(PasswordResetCode.user_id == user_id, PasswordResetCode.used_at.is_(None))
            .values(used_at=now)
        )
