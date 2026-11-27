"""Consistent translation from exceptions to HTTP error responses."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from municipaldata.core.exceptions import ApplicationError
from municipaldata.schemas.error import ErrorResponse, ValidationErrorDetail


def _error_response(error: ErrorResponse, status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error.model_dump(mode="json", exclude_none=True),
    )


async def handle_application_error(
    _request: Request,
    exception: ApplicationError,
) -> JSONResponse:
    return _error_response(
        ErrorResponse(code=exception.code, message=exception.message),
        exception.status_code,
    )


async def handle_validation_error(
    _request: Request,
    exception: RequestValidationError,
) -> JSONResponse:
    details = [
        ValidationErrorDetail(
            field=".".join(str(part) for part in error["loc"]),
            message=error["msg"],
            type=error["type"],
        )
        for error in exception.errors()
    ]
    return _error_response(
        ErrorResponse(
            code="validation_error",
            message="Request validation failed.",
            details=details,
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


async def handle_http_error(
    _request: Request,
    exception: HTTPException,
) -> JSONResponse:
    message = (
        exception.detail
        if isinstance(exception.detail, str)
        else "The request could not be processed."
    )
    return _error_response(
        ErrorResponse(code="http_error", message=message),
        exception.status_code,
    )


def register_exception_handlers(application: FastAPI) -> None:
    """Register error translation for expected request failures."""
    application.add_exception_handler(ApplicationError, handle_application_error)
    application.add_exception_handler(RequestValidationError, handle_validation_error)
    application.add_exception_handler(HTTPException, handle_http_error)
