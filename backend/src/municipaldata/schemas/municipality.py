"""Municipality API contracts and input validation."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _normalize_text(value: str) -> str:
    normalized = " ".join(value.split())
    if not normalized:
        raise ValueError("Value must contain visible characters.")
    return normalized


class MunicipalityCreate(BaseModel):
    """Fields accepted when creating a municipality."""

    model_config = ConfigDict(extra="forbid")

    ibge_code: str = Field(
        pattern=r"^42\d{5}$",
        description="Seven-digit IBGE municipality code for Santa Catarina.",
        examples=["4205407"],
    )
    name: str = Field(min_length=1, max_length=150, examples=["Florianópolis"])
    region: str = Field(min_length=1, max_length=100, examples=["Grande Florianópolis"])
    population: int | None = Field(default=None, ge=0)

    @field_validator("name", "region")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        return _normalize_text(value)


class MunicipalityUpdate(BaseModel):
    """Mutable municipality fields accepted by partial updates."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=150)
    region: str | None = Field(default=None, min_length=1, max_length=100)
    population: int | None = Field(default=None, ge=0)

    @field_validator("name", "region")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return _normalize_text(value) if value is not None else None

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "MunicipalityUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        for field_name in ("name", "region"):
            if (
                field_name in self.model_fields_set
                and getattr(self, field_name) is None
            ):
                raise ValueError(f"'{field_name}' cannot be null.")
        return self


class MunicipalityResponse(BaseModel):
    """Municipality representation returned to API clients."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ibge_code: str
    name: str
    region: str
    state: Literal["SC"]
    population: int | None
    data_source: Literal["manual", "ibge"]
    created_at: datetime
    updated_at: datetime


class MunicipalityListResponse(BaseModel):
    """Paginated municipality collection."""

    items: list[MunicipalityResponse]
    total: int
    offset: int
    limit: int
