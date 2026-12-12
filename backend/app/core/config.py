from functools import lru_cache
from pathlib import Path
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import Field, PostgresDsn, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: PostgresDsn
    db_pool_size: int = Field(10, ge=1, le=100)

    # No default on purpose: the app must not start with a guessable signing key.
    jwt_secret: SecretStr = Field(min_length=32)
    access_token_minutes: int = Field(15, ge=1, le=120)
    refresh_token_days: int = Field(14, ge=1, le=90)
    cookie_secure: bool = True

    login_window_minutes: int = Field(15, ge=1)
    login_max_failures_per_account: int = Field(5, ge=3)
    login_max_failures_per_ip: int = Field(30, ge=5)

    cors_origins: list[str] = []
    # Only set when the API is reachable exclusively through our own reverse proxy.
    trust_proxy_headers: bool = False
    docs_enabled: bool = True
    log_level: str = "INFO"
    log_json: bool = True

    farm_timezone: str = "Asia/Tashkent"
    upload_dir: Path = BACKEND_DIR / "var" / "uploads"
    # Single-service hosting (Render): the API also serves the built web app and runs the jobs.
    static_dir: Path | None = None
    run_jobs_in_process: bool = False
    max_photo_bytes: int = 5 * 1024 * 1024

    # Password reset by email. "file" writes messages to email_outbox_dir (development only).
    email_backend: Literal["smtp", "file", "disabled"] = "disabled"
    email_from: str = "AsalAri Pro <no-reply@localhost>"
    email_outbox_dir: Path = BACKEND_DIR / "var" / "outbox"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: SecretStr | None = None
    smtp_ssl: bool = False  # True for port 465; otherwise STARTTLS is used
    reset_code_minutes: int = Field(15, ge=5, le=60)

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.farm_timezone)

    @property
    def sqlalchemy_url(self) -> str:
        return str(self.database_url).replace("postgresql://", "postgresql+psycopg://", 1)

    @model_validator(mode="after")
    def _check_production(self) -> Self:
        ZoneInfo(self.farm_timezone)  # fail fast on a typo
        if "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS must list explicit origins; '*' is not allowed")
        if self.environment == "production" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true in production")
        if self.environment == "production" and self.email_backend == "file":
            raise ValueError("EMAIL_BACKEND=file is for development only")
        if self.email_backend == "smtp" and not self.smtp_host:
            raise ValueError("EMAIL_BACKEND=smtp needs SMTP_HOST")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
