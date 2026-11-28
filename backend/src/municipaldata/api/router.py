"""Top-level API router composition."""

from fastapi import APIRouter

from municipaldata.api.routes import (
    file_imports,
    financial,
    health,
    municipalities,
    readiness,
    security,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(readiness.router)
api_router.include_router(municipalities.router, prefix="/api/v1")
api_router.include_router(file_imports.router, prefix="/api/v1")
api_router.include_router(financial.router, prefix="/api/v1")
api_router.include_router(security.router, prefix="/api/v1")
