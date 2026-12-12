import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings

ALGORITHM = "HS256"
ISSUER = "asalari"

_hasher = PasswordHasher()
# Verified when the username does not exist, so response time does not reveal it.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))

MIN_PASSWORD_LENGTH = 10
_COMMON = {"password12", "1234567890", "qwertyuiop", "asalari123", "0987654321", "administrator"}


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        ok = _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return ok and password_hash is not None


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def password_problem(password: str, username: str = "") -> str | None:
    """Return a user-facing reason when the password is too weak, else None."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Parol kamida {MIN_PASSWORD_LENGTH} belgidan iborat bo'lishi kerak"
    if password.lower() in _COMMON or len(set(password)) < 5:
        return "Parol juda oddiy"
    if username and username.lower() in password.lower():
        return "Parol tarkibida login bo'lmasligi kerak"
    return None


def new_opaque_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    # High-entropy random input, so a fast hash is sufficient here.
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID


def create_access_token(user_id: uuid.UUID, session_id: uuid.UUID) -> tuple[str, int]:
    settings = get_settings()
    lifetime = timedelta(minutes=settings.access_token_minutes)
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iss": ISSUER,
        "typ": "access",
        "iat": now,
        "exp": now + lifetime,
    }
    token = jwt.encode(payload, settings.jwt_secret.get_secret_value(), ALGORITHM)
    return token, int(lifetime.total_seconds())


def decode_access_token(token: str) -> AccessClaims | None:
    try:
        data = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub", "sid", "iss"]},
        )
        if data.get("typ") != "access":
            return None
        return AccessClaims(uuid.UUID(data["sub"]), uuid.UUID(data["sid"]))
    except (jwt.InvalidTokenError, ValueError):
        return None
