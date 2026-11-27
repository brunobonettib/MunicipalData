"""Environment-backed application settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables or local files."""

    model_config = SettingsConfigDict(
        env_prefix="MUNICIPALDATA_",
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://municipaldata:municipaldata_dev@localhost:55432/"
        "municipaldata"
    )
    database_echo: bool = False
    max_upload_size_bytes: int = 5 * 1024 * 1024
    max_import_rows: int = 10_000


@lru_cache
def get_settings() -> Settings:
    """Return a process-wide settings snapshot."""
    return Settings()
