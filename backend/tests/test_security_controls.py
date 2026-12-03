"""Focused tests for security configuration and perimeter controls."""

import pytest
from fastapi import status
from fastapi.requests import Request
from fastapi.testclient import TestClient
from pydantic import ValidationError

from municipaldata.core.client_ip import resolve_client_ip
from municipaldata.core.config import Settings
from municipaldata.core.exceptions import RateLimitError
from municipaldata.core.rate_limit import LoginRateLimiter
from municipaldata.main import app
from municipaldata.schemas.security import validate_password


def _request(peer: str, forwarded_for: str | None = None) -> Request:
    headers = []
    if forwarded_for is not None:
        headers.append((b"x-forwarded-for", forwarded_for.encode("ascii")))
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": headers,
            "client": (peer, 12345),
        }
    )


def test_client_ip_ignores_forwarding_from_untrusted_peer() -> None:
    request = _request("203.0.113.8", "198.51.100.9")

    assert resolve_client_ip(request, ["10.0.0.0/8"]) == "203.0.113.8"


def test_client_ip_walks_trusted_proxy_chain_from_the_right() -> None:
    request = _request("10.0.0.5", "198.51.100.9, invalid, 10.0.0.4")

    assert resolve_client_ip(request, ["10.0.0.0/8"]) == "198.51.100.9"


def test_client_ip_falls_back_to_peer_when_entire_chain_is_trusted() -> None:
    request = _request("10.0.0.5", "10.0.0.3, 10.0.0.4")

    assert resolve_client_ip(request, ["10.0.0.0/8"]) == "10.0.0.5"


def test_login_limiter_blocks_attempts_inside_window() -> None:
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=60)

    limiter.check("192.0.2.1", "user@example.test")
    limiter.check("192.0.2.1", "user@example.test")

    with pytest.raises(RateLimitError):
        limiter.check("192.0.2.1", "user@example.test")


def test_login_limiter_bounds_high_cardinality_and_limits_ip() -> None:
    limiter = LoginRateLimiter(
        max_attempts=100,
        window_seconds=60,
        max_tracked_keys=12,
    )

    for index in range(200):
        limiter.check(f"192.0.2.{index % 50}", f"attacker-{index}@example.test")

    assert limiter.tracked_key_count <= 12

    strict_ip_limiter = LoginRateLimiter(max_attempts=2, window_seconds=60)
    strict_ip_limiter.check("198.51.100.5", "first@example.test")
    strict_ip_limiter.check("198.51.100.5", "second@example.test")
    with pytest.raises(RateLimitError):
        strict_ip_limiter.check("198.51.100.5", "third@example.test")


def test_login_limiter_pins_an_existing_dimension_during_lru_eviction() -> None:
    limiter = LoginRateLimiter(
        max_attempts=10,
        window_seconds=60,
        max_tracked_keys=4,
    )
    limiter.check("198.51.100.1", "first@example.test")
    limiter.check("198.51.100.2", "second@example.test")

    limiter.check("198.51.100.1", "third@example.test")

    assert limiter.tracked_key_count == 4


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
        browser_cookie_secure=True,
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
