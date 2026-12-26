"""Application settings, read from environment variables or backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = "sqlite:///data/marketmind.db"
    # Comma-separated so that it stays easy to write in a .env file.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    allowed_hosts: str = "localhost,127.0.0.1"
    log_level: str = "INFO"

    alpha_vantage_api_key: SecretStr | None = None
    alpha_vantage_daily_limit: int = Field(default=25, ge=1)
    alpha_vantage_min_interval_seconds: float = Field(default=1.5, ge=0)
    alpha_vantage_cache_hours: float = Field(default=12, gt=0)

    max_csv_bytes: int = Field(default=5 * 1024 * 1024, gt=0)
    max_csv_rows: int = Field(default=50_000, gt=0)

    @field_validator("alpha_vantage_api_key", mode="before")
    @classmethod
    def blank_key_is_missing(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("database_url")
    @classmethod
    def anchor_relative_sqlite_path(cls, value: str) -> str:
        """Resolve relative SQLite paths against backend/, not the working directory."""
        prefix = "sqlite:///"
        path = value.removeprefix(prefix)
        if value.startswith(prefix) and path != ":memory:" and not Path(path).is_absolute():
            return prefix + (BACKEND_DIR / path).as_posix()
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return _split(self.cors_origins)

    @property
    def allowed_host_list(self) -> list[str]:
        return _split(self.allowed_hosts)


def _split(value: str) -> list[str]:
    return [item.strip().rstrip("/") for item in value.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
