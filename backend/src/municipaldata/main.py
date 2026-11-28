"""FastAPI application entry point."""

import json
import logging
from time import perf_counter
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from municipaldata.api.router import api_router
from municipaldata.core.config import get_settings
from municipaldata.core.exception_handlers import register_exception_handlers
from municipaldata.database.session import SessionLocal
from municipaldata.services.security import AuditService

logger = logging.getLogger("municipaldata.http")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title="MunicipalData API",
        description="API for public municipal financial data.",
        version="0.1.0",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @application.middleware("http")
    async def request_observability(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid4()))[:100]
        request.state.request_id = request_id
        started = perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        duration_ms = round((perf_counter() - started) * 1000, 2)
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                }
            )
        )
        user = getattr(request.state, "user", None)
        if (
            user is not None
            and request.method in {"POST", "PATCH", "DELETE"}
            and request.url.path.startswith("/api/v1/")
            and response.status_code < 400
            and request.url.path != "/api/v1/auth/login"
        ):
            try:
                with SessionLocal() as session:
                    AuditService(session).record(
                        actor_user_id=user.id,
                        action=f"HTTP_{request.method}",
                        resource_type=request.url.path.split("/")[3],
                        resource_id=request.url.path.rsplit("/", 1)[-1],
                        request_id=request_id,
                        ip_address=request.client.host if request.client else None,
                        details={
                            "path": request.url.path,
                            "status": response.status_code,
                        },
                    )
                    session.commit()
            except Exception:
                logger.exception("Unable to persist HTTP audit event")
        return response

    application.include_router(api_router)
    register_exception_handlers(application)
    return application


app = create_app()


def run() -> None:
    """Run the API through the installed ``municipaldata`` command."""
    uvicorn.run("municipaldata.main:app", host="127.0.0.1", port=8000)
