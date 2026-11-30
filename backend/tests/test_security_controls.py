"""Focused tests for security configuration and perimeter controls."""

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from pydantic import ValidationError

from municipaldata.core.config import Settings
from municipaldata.core.exceptions import RateLimitError
from municipaldata.core.rate_limit import LoginRateLimiter
from municipaldata.main import app
from municipaldata.schemas.security import validate_password


def test_login_limiter_blocks_attempts_inside_window() -> None:
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=60)

    limiter.check("client:user")
    limiter.check("client:user")

    with pytest.raises(RateLimitError):
        limiter.check("client:user")


def test_production_rejects_repository_development_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production")


@pytest.mark.parametrize(
    "secret",
    [
        "local-compose-secret-change-before-production",
        "too-short",
        "development-secret-with-more-than-thirty-two-characters",
    ],
)
def test_production_rejects_other_unsafe_secrets(secret: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production", jwt_secret=secret)


def test_production_accepts_a_long_non_development_secret() -> None:
    settings = Settings(
        environment="production",
        jwt_secret="9f02c31b7e814385aa529b6a1dcd7f48",
    )

    assert settings.environment == "production"


@pytest.mark.parametrize(
    "password",
    ["short", "alllowercase123", "ALLUPPERCASE123", "NoDigitsPassword!"],
)
def test_password_policy_rejects_weak_values(password: str) -> None:
    with pytest.raises(ValueError):
        validate_password(password)


def test_protected_route_requires_bearer_token_and_cors_is_restricted() -> None:
    with TestClient(app) as client:
        unauthorized = client.get("/api/v1/financial/dashboard")
        allowed_preflight = client.options(
            "/api/v1/financial/dashboard",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        denied_preflight = client.options(
            "/api/v1/financial/dashboard",
            headers={
                "Origin": "https://untrusted.example",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert unauthorized.status_code == status.HTTP_401_UNAUTHORIZED
    assert allowed_preflight.status_code == status.HTTP_200_OK
    assert allowed_preflight.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )
    assert denied_preflight.status_code == status.HTTP_400_BAD_REQUEST
