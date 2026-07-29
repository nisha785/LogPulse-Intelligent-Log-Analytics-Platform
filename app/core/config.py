"""
app/core/config.py
──────────────────
Centralised settings management via pydantic-settings.
All values are read from environment variables / .env file.
"""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application-wide configuration.

    Values are loaded (in priority order) from:
      1. Real environment variables
      2. .env file (project root)
      3. Defaults defined below
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────────────
    app_name: str = "LogPulse"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = True

    # ── Server ────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000

    # ── MySQL Database ────────────────────────────────────────────────────
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "logpulse_db"
    db_user: str = "root"
    db_password: str = ""

    @property
    def database_url(self) -> str:
        """Async-compatible MySQL DSN (PyMySQL driver)."""
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    # ── JWT ───────────────────────────────────────────────────────────────
    jwt_secret_key: str = "change_me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # ── File Upload ───────────────────────────────────────────────────────
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 50
    allowed_extensions: str = ".log,.txt,.csv"

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {ext.strip().lower() for ext in self.allowed_extensions.split(",")}

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    # ── CORS ──────────────────────────────────────────────────────────────
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    # ── Logging ───────────────────────────────────────────────────────────
    log_level: str = "INFO"
    log_file: str = "logs/logpulse.log"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.
    Use this throughout the application instead of instantiating Settings()
    directly to avoid re-reading the .env file on every call.
    """
    return Settings()


# Convenience alias used by other modules
settings: Settings = get_settings()
