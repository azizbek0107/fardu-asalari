import hashlib
import hmac
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core import security
from app.core.config import get_settings
from app.core.exceptions import (
    NotFoundError,
    RuleViolationError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UnauthorizedError,
)
from app.modules.audit import service as audit
from app.modules.auth.models import (
    AuthSession,
    LoginAttempt,
    PasswordResetCode,
    PasswordResetToken,
    RefreshToken,
)
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import AuthSessionOut
from app.modules.users.models import User
from app.shared import clock
from app.shared.email import email_enabled

logger = logging.getLogger(__name__)

# A second request carrying the token that was rotated a moment ago is a lost response or a
# parallel tab, not theft: it is refused without killing the session.
ROTATION_GRACE = timedelta(seconds=10)
RESET_TOKEN_LIFETIME = timedelta(hours=1)
RESET_CODE_MAX_ATTEMPTS = 5
RESET_REQUESTS_PER_CONTACT = 3
RESET_REQUESTS_PER_IP = 10
RESET_MESSAGE = "Ma'lumotlar to'g'ri bo'lsa, emailingizga tasdiqlash kodi yuborildi"
ACCOUNT_LIMIT_FACTOR = 10
PIN_MAX_FAILURES = 5
# Too easy to guess even within five attempts.
WEAK_PINS = {"1234", "4321", "0123", "3210", "1111", "0000", "2580", "1212", "6969", "1122"}


@dataclass(frozen=True)
class PendingEmail:
    to: str
    subject: str
    text: str


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    expires_in: int
    refresh_token: str


def check_password_strength(password: str, username: str) -> None:
    problem = security.password_problem(password, username)
    if problem:
        raise RuleViolationError(problem, code="weak_password")


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuthRepository(db)
        self.settings = get_settings()

    def login(self, username: str, password: str, ip: str, user_agent: str | None) -> IssuedTokens:
        username = username.lower()
        self.repo.serialize_logins(username)
        self._check_rate_limit(username, ip)

        user = self.repo.user_by_username(username)
        valid = security.verify_password(password, user.password_hash if user else None)
        ok = valid and user is not None and user.is_active
        self.db.add(LoginAttempt(username=username, ip=ip, success=ok))
        if not ok or user is None:
            self.db.commit()  # keep the failed attempt although the request ends with an error
            logger.warning("login failed", extra={"ip": ip})
            raise UnauthorizedError("Login yoki parol noto'g'ri", code="invalid_credentials")

        if security.needs_rehash(user.password_hash):
            user.password_hash = security.hash_password(password)
        now = clock.utcnow()
        user.last_login_at = now
        session = AuthSession(
            user_id=user.id,
            ip=ip,
            user_agent=(user_agent or "")[:200],
            last_used_at=now,
            expires_at=now + timedelta(days=self.settings.refresh_token_days),
        )
        self.db.add(session)
        self.db.flush()
        return self._issue(session)

    def refresh(self, token: str | None) -> IssuedTokens:
        invalid = UnauthorizedError("Sessiya yakunlangan, qayta kiring", code="invalid_refresh")
        stored = self.repo.refresh_token_for_update(security.hash_token(token)) if token else None
        if stored is None:
            raise invalid
        session = self.db.get_one(AuthSession, stored.session_id)
        user = self.db.get_one(User, session.user_id)
        now = clock.utcnow()
        if session.revoked_at is not None or session.expires_at <= now or not user.is_active:
            raise invalid
        if stored.rotated_at is not None:
            if now - stored.rotated_at > ROTATION_GRACE:
                session.revoked_at = now
                session.revoke_reason = "refresh_reuse"
                audit.record(self.db, None, "auth.refresh_reuse", "user", user.id, {"session": session.id})
                self.db.commit()
                logger.warning("refresh token reuse detected", extra={"session_id": str(session.id)})
            raise invalid
        stored.rotated_at = now
        session.last_used_at = now
        return self._issue(session)

    def logout(self, token: str | None) -> None:
        stored = self.repo.refresh_token_for_update(security.hash_token(token)) if token else None
        if stored is None:
            return
        session = self.db.get_one(AuthSession, stored.session_id)
        if session.revoked_at is None:
            session.revoked_at = clock.utcnow()
            session.revoke_reason = "logout"

    def me(self, actor: Actor) -> User:
        return self.db.get_one(User, actor.user_id)

    def sessions(self, actor: Actor) -> list[AuthSessionOut]:
        return [
            AuthSessionOut(
                id=s.id,
                ip=s.ip,
                user_agent=s.user_agent,
                created_at=s.created_at,
                last_used_at=s.last_used_at,
                is_current=s.id == actor.session_id,
            )
            for s in self.repo.active_sessions(actor.user_id, clock.utcnow())
        ]

    def revoke_session(self, actor: Actor, session_id: uuid.UUID) -> None:
        session = self.db.get(AuthSession, session_id)
        if session is None or session.user_id != actor.user_id:
            raise NotFoundError("Sessiya topilmadi")
        if session.revoked_at is None:
            session.revoked_at = clock.utcnow()
            session.revoke_reason = "revoked_by_user"

    def change_password(self, actor: Actor, current: str, new: str) -> None:
        user = self.db.get_one(User, actor.user_id)
        key = f"pw:{user.id}"
        self.repo.serialize_logins(key)
        self._check_rate_limit(key, actor.ip)
        if not security.verify_password(current, user.password_hash):
            self.db.add(LoginAttempt(username=key, ip=actor.ip, success=False))
            self.db.commit()
            raise RuleViolationError("Joriy parol noto'g'ri", code="invalid_password")
        if current == new:
            raise RuleViolationError("Yangi parol eskisidan farq qilishi kerak", code="same_password")
        check_password_strength(new, user.username)
        self._set_password(user, new, keep=actor.session_id)
        audit.record(self.db, actor, "auth.password_changed", "user", user.id)

    # --- PIN: quick unlock of the app ---------------------------------------------------------------
    def set_pin(self, actor: Actor, pin: str, password: str | None) -> None:
        user = self.db.get_one(User, actor.user_id)
        if user.pin_hash is not None:
            key = f"pw:{user.id}"
            self.repo.serialize_logins(key)
            self._check_rate_limit(key, actor.ip)
            if not password or not security.verify_password(password, user.password_hash):
                self.db.add(LoginAttempt(username=key, ip=actor.ip, success=False))
                self.db.commit()
                raise RuleViolationError("Parol noto'g'ri", code="invalid_password")
        if pin in WEAK_PINS or len(set(pin)) == 1:
            raise RuleViolationError("Bu PIN juda oson. Boshqa 4 ta raqam tanlang", code="weak_pin")
        user.pin_hash = security.hash_password(pin)
        audit.record(self.db, actor, "auth.pin_set", "user", user.id)

    def verify_pin(self, actor: Actor, pin: str) -> None:
        """Wrong PIN five times in a row ends the session: the password is needed again."""
        user = self.db.get_one(User, actor.user_id)
        if user.pin_hash is None:
            raise RuleViolationError("PIN o'rnatilmagan", code="pin_not_set")
        key = f"pin:{user.id}"
        self.repo.serialize_logins(key)
        window_start = clock.utcnow() - timedelta(minutes=self.settings.login_window_minutes)
        last_ok = self.repo.last_success(key, actor.ip)
        since = max(window_start, last_ok) if last_ok else window_start
        if security.verify_password(pin, user.pin_hash):
            self.db.add(LoginAttempt(username=key, ip=actor.ip, success=True))
            return
        self.db.add(LoginAttempt(username=key, ip=actor.ip, success=False))
        # The attempt just added is already counted (autoflush).
        left = PIN_MAX_FAILURES - self.repo.failures(since, username=key, ip=actor.ip)
        if left <= 0:
            session = self.db.get_one(AuthSession, actor.session_id)
            session.revoked_at = clock.utcnow()
            session.revoke_reason = "pin_failures"
            self.db.commit()
            raise UnauthorizedError(
                "PIN 5 marta xato kiritildi. Login va parol bilan qayta kiring", code="pin_locked"
            )
        self.db.commit()
        raise RuleViolationError(
            f"PIN noto'g'ri. Yana {left} ta urinish qoldi", code="invalid_pin", details={"left": left}
        )

    def create_reset_token(self, actor: Actor, user: User) -> str:
        """One-time token an administrator hands to the employee in person."""
        token = security.new_opaque_token()
        self.db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=security.hash_token(token),
                expires_at=clock.utcnow() + RESET_TOKEN_LIFETIME,
                created_by=actor.user_id,
            )
        )
        audit.record(self.db, actor, "auth.reset_token_created", "user", user.id)
        return token

    def confirm_reset(self, token: str, new_password: str) -> None:
        stored = self.repo.reset_token_for_update(security.hash_token(token))
        now = clock.utcnow()
        if stored is None or stored.used_at is not None or stored.expires_at <= now:
            raise RuleViolationError("Tiklash kodi yaroqsiz yoki muddati o'tgan", code="invalid_reset_token")
        user = self.db.get_one(User, stored.user_id)
        check_password_strength(new_password, user.username)
        stored.used_at = now
        self._set_password(user, new_password)
        audit.record(self.db, None, "auth.password_reset", "user", user.id)

    # --- reset by emailed code ----------------------------------------------------
    def request_reset_code(self, email: str, phone: str, ip: str) -> PendingEmail | None:
        """Creates a code when the email and phone belong to one active user.

        The endpoint answers the same way either way and sends the email after the response,
        so the reply never reveals whether an account exists.
        """
        if not email_enabled():
            raise ServiceUnavailableError(
                "Email orqali tiklash sozlanmagan. Administratorga murojaat qiling", code="email_disabled"
            )
        key = f"reset:{email.lower()}"
        self.repo.serialize_logins(key)
        window = clock.utcnow() - timedelta(minutes=self.settings.login_window_minutes)
        if (
            self.repo.attempts(window, username=key) >= RESET_REQUESTS_PER_CONTACT
            or self.repo.attempts(window, ip=ip, prefix="reset:") >= RESET_REQUESTS_PER_IP
        ):
            minutes = self.settings.login_window_minutes
            raise TooManyRequestsError(
                f"Juda ko'p so'rov. {minutes} daqiqadan so'ng urinib ko'ring",
                headers={"Retry-After": str(minutes * 60)},
            )
        self.db.add(LoginAttempt(username=key, ip=ip, success=False))
        users = self.repo.users_by_contact(email, phone)
        if not users:
            logger.info("password reset requested for an unknown contact", extra={"ip": ip})
            return None
        user = users[0]
        now = clock.utcnow()
        self.repo.close_reset_codes(user.id, now)
        code = f"{secrets.randbelow(10**6):06d}"
        minutes = self.settings.reset_code_minutes
        self.db.add(
            PasswordResetCode(
                user_id=user.id,
                code_hash=self._code_hash(user.id, code),
                expires_at=now + timedelta(minutes=minutes),
                ip=ip,
            )
        )
        audit.record(self.db, None, "auth.reset_code_sent", "user", user.id, {"ip": ip})
        return PendingEmail(
            to=user.email or email,
            subject=f"Parolni tiklash kodi: {code}",
            text=(
                f"Assalomu alaykum, {user.full_name}!\n\n"
                f"AsalAri Pro tizimida parolni tiklash kodi: {code}\n"
                f"Kod {minutes} daqiqa amal qiladi va faqat bir marta ishlaydi.\n\n"
                "Agar buni siz so'ramagan bo'lsangiz, xatga e'tibor bermang: parolingiz o'zgarmaydi.\n"
            ),
        )

    def confirm_reset_code(self, email: str, phone: str, code: str, new_password: str) -> None:
        invalid = RuleViolationError("Kod noto'g'ri yoki muddati o'tgan", code="invalid_reset_code")
        users = self.repo.users_by_contact(email, phone)
        if not users:
            raise invalid
        user = users[0]
        now = clock.utcnow()
        stored = self.repo.open_reset_code(user.id, now)
        if stored is None or stored.attempts >= RESET_CODE_MAX_ATTEMPTS:
            raise invalid
        if not hmac.compare_digest(stored.code_hash, self._code_hash(user.id, code)):
            stored.attempts += 1
            left = RESET_CODE_MAX_ATTEMPTS - stored.attempts
            self.db.commit()  # a wrong try must count although the request ends with an error
            if left <= 0:
                raise RuleViolationError("Urinishlar tugadi. Yangi kod so'rang", code="reset_code_exhausted")
            raise RuleViolationError(
                f"Kod noto'g'ri. Yana {left} ta urinish qoldi", code="invalid_reset_code"
            )
        check_password_strength(new_password, user.username)
        stored.used_at = now
        self._set_password(user, new_password)
        audit.record(self.db, None, "auth.password_reset_by_code", "user", user.id)

    def _code_hash(self, user_id: uuid.UUID, code: str) -> str:
        secret = self.settings.jwt_secret.get_secret_value().encode()
        return hmac.new(secret, f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()

    def _set_password(self, user: User, password: str, *, keep: uuid.UUID | None = None) -> None:
        user.password_hash = security.hash_password(password)
        user.must_change_password = False
        self.repo.revoke_user_sessions(user.id, clock.utcnow(), "password_changed", keep=keep)

    def _check_rate_limit(self, username: str, ip: str) -> None:
        window = timedelta(minutes=self.settings.login_window_minutes)
        since = clock.utcnow() - window
        last_ok = self.repo.last_success(username, ip)
        pair_since = max(since, last_ok) if last_ok else since
        limit = self.settings.login_max_failures_per_account
        blocked = (
            self.repo.failures(pair_since, username=username, ip=ip) >= limit
            or self.repo.failures(since, ip=ip) >= self.settings.login_max_failures_per_ip
            or self.repo.failures(since, username=username) >= limit * ACCOUNT_LIMIT_FACTOR
        )
        if blocked:
            raise TooManyRequestsError(
                f"Urinishlar soni oshib ketdi. {self.settings.login_window_minutes} daqiqadan so'ng urinib ko'ring",
                headers={"Retry-After": str(int(window.total_seconds()))},
            )

    def _issue(self, session: AuthSession) -> IssuedTokens:
        refresh = security.new_opaque_token()
        self.db.add(RefreshToken(session_id=session.id, token_hash=security.hash_token(refresh)))
        access, expires_in = security.create_access_token(session.user_id, session.id)
        return IssuedTokens(access, expires_in, refresh)
