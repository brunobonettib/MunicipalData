"""Readiness endpoint contracts."""

from typing import Literal

from pydantic import BaseModel


class ReadinessResponse(BaseModel):
    """Service readiness after required dependencies are checked."""

    status: Literal["ready"]
    database: Literal["available"]
