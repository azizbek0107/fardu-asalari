"""Outgoing email. SMTP in production; in development the message is written to a file instead."""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from app.core.config import get_settings
from app.shared import clock

logger = logging.getLogger(__name__)


class EmailNotConfiguredError(RuntimeError):
    pass


def email_enabled() -> bool:
    settings = get_settings()
    return settings.email_backend == "file" or (settings.email_backend == "smtp" and bool(settings.smtp_host))


def send_email(to: str, subject: str, text: str) -> None:
    settings = get_settings()
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)

    if settings.email_backend == "file":
        # Development only: the message lands in a folder instead of a mailbox.
        outbox: Path = settings.email_outbox_dir
        outbox.mkdir(parents=True, exist_ok=True)
        name = f"{clock.utcnow():%Y%m%dT%H%M%S%f}_{to.replace('@', '_at_')}.eml"
        (outbox / name).write_bytes(bytes(message))
        logger.info("email written to outbox", extra={"file": name})
        return
    if settings.email_backend != "smtp" or not settings.smtp_host:
        raise EmailNotConfiguredError("Email sending is not configured")

    password = settings.smtp_password.get_secret_value() if settings.smtp_password else None
    if settings.smtp_ssl:
        with smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=20, context=ssl.create_default_context()
        ) as smtp:
            if settings.smtp_user and password:
                smtp.login(settings.smtp_user, password)
            smtp.send_message(message)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_user and password:
                smtp.login(settings.smtp_user, password)
            smtp.send_message(message)
    logger.info("email sent")
