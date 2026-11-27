"""FastAPI application entry point."""

import uvicorn
from fastapi import FastAPI

from municipaldata.api.router import api_router
from municipaldata.core.exception_handlers import register_exception_handlers


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="MunicipalData API",
        description="API for public municipal financial data.",
        version="0.1.0",
    )
    application.include_router(api_router)
    register_exception_handlers(application)
    return application


app = create_app()


def run() -> None:
    """Run the API through the installed ``municipaldata`` command."""
    uvicorn.run("municipaldata.main:app", host="127.0.0.1", port=8000)
