"""Environment-backed application settings."""

from functools import lru_cache

from pydantic import model_validator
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
    jwt_secret: str = "local-development-secret-change-before-production"
    jwt_algorithm: str = "HS256"
    jwt_access_minutes: int = 60
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    login_max_attempts: int = 5
    login_window_seconds: int = 60
    login_max_tracked_keys: int = 10_000
    trusted_proxy_networks: str = ""
    browser_session_cookie: str = "municipaldata_session"
    browser_csrf_cookie: str = "municipaldata_csrf"
    browser_cookie_secure: bool = False

    @property
    def allowed_origins(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def trusted_proxy_network_list(self) -> list[str]:
        return [
            network.strip()
            for network in self.trusted_proxy_networks.split(",")
            if network.strip()
        ]

    @model_validator(mode="after")
    def reject_development_secret_in_production(self) -> "Settings":
        normalized_secret = self.jwt_secret.casefold()
        unsafe_production_secret = (
            len(self.jwt_secret) < 32
            or normalized_secret.startswith(("local-", "development-"))
            or "change-before-production" in normalized_secret
        )
        if self.environment == "production" and unsafe_production_secret:
            raise ValueError(
                "MUNICIPALDATA_JWT_SECRET must be a non-development secret with "
                "at least 32 characters in production."
            )
        if self.environment == "production" and not self.browser_cookie_secure:
            raise ValueError(
                "MUNICIPALDATA_BROWSER_COOKIE_SECURE must be true in production."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a process-wide settings snapshot."""
    return Settings()
