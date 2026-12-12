"""Single source of time, so business dates follow the farm's timezone and tests can control them."""

from datetime import UTC, date, datetime, time

from app.core.config import get_settings


def utcnow() -> datetime:
    return datetime.now(UTC)


def local_now() -> datetime:
    return utcnow().astimezone(get_settings().tz)


def today() -> date:
    return local_now().date()


def to_local(value: datetime) -> datetime:
    return value.astimezone(get_settings().tz)


def day_start(value: date) -> datetime:
    """UTC-comparable instant at which a local calendar day begins."""
    return datetime.combine(value, time.min, tzinfo=get_settings().tz)
