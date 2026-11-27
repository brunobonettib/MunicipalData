"""Top-level API router composition."""

from fastapi import APIRouter

from municipaldata.api.routes import health, municipalities, readiness

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(readiness.router)
api_router.include_router(municipalities.router, prefix="/api/v1")
