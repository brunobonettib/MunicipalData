"""Standard API error contracts."""

from pydantic import BaseModel


class ValidationErrorDetail(BaseModel):
    """A single invalid request field."""

    field: str
    message: str
    type: str


class ErrorResponse(BaseModel):
    """Error envelope returned for expected request failures."""

    code: str
    message: str
    details: list[ValidationErrorDetail] | None = None
