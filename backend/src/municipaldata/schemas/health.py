"""Health endpoint contracts."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response returned by the service health check."""

    status: Literal["healthy"]
    service: str
