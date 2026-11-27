"""Service health routes."""

from fastapi import APIRouter, status

from municipaldata.schemas.health import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check API health",
)
def get_health() -> HealthResponse:
    """Report whether the API process is available."""
    return HealthResponse(status="healthy", service="MunicipalData API")
