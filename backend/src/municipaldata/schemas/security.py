"""Authentication, user management, and audit contracts."""

import re
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

RoleCode = Literal["ADMIN", "ANALYST", "VIEWER"]
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize_email(value: str) -> str:
    normalized = value.strip().casefold()
    if len(normalized) > 254 or not EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("A valid e-mail address is required.")
    return normalized


def validate_password(value: str) -> str:
    if not 12 <= len(value) <= 128:
        raise ValueError("Password must contain between 12 and 128 characters.")
    if not (re.search(r"[a-z]", value) and re.search(r"[A-Z]", value)):
        raise ValueError("Password must contain upper- and lowercase letters.")
    if not re.search(r"\d", value):
        raise ValueError("Password must contain a number.")
    return value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def email_is_valid(cls, value: str) -> str:
        return normalize_email(value)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class BrowserSessionResponse(BaseModel):
    user: "UserResponse"


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: RoleCode
    name: str
    description: str


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: RoleResponse
    active: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str
    full_name: str = Field(min_length=1, max_length=150)
    password: str
    role: RoleCode

    @field_validator("email")
    @classmethod
    def email_is_valid(cls, value: str) -> str:
        return normalize_email(value)

    @field_validator("password")
    @classmethod
    def password_is_strong(cls, value: str) -> str:
        return validate_password(value)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    role: RoleCode | None = None
    active: bool | None = None
    password: str | None = None

    @field_validator("password")
    @classmethod
    def password_is_strong(cls, value: str | None) -> str | None:
        return validate_password(value) if value is not None else None

    @model_validator(mode="after")
    def require_change(self) -> "UserUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        return self


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    offset: int
    limit: int


class AuditEventResponse(BaseModel):
    id: UUID
    actor_user_id: UUID | None
    actor_email: str | None
    action: str
    resource_type: str
    resource_id: str | None
    request_id: str | None
    ip_address: str | None
    details: dict[str, Any]
    created_at: datetime


class AuditEventListResponse(BaseModel):
    items: list[AuditEventResponse]
    total: int
    offset: int
    limit: int
