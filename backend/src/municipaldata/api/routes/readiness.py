"""Service dependency readiness route."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from municipaldata.core.exceptions import DatabaseUnavailableError
from municipaldata.database.session import get_session
from municipaldata.schemas.error import ErrorResponse
from municipaldata.schemas.readiness import ReadinessResponse

router = APIRouter(tags=["Health"])
DatabaseSession = Annotated[Session, Depends(get_session)]


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    status_code=status.HTTP_200_OK,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ErrorResponse}},
    summary="Check service dependencies",
)
def get_readiness(session: DatabaseSession) -> ReadinessResponse:
    """Verify that the database accepts a trivial query."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise DatabaseUnavailableError from error
    return ReadinessResponse(status="ready", database="available")
