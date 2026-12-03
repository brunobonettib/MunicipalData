"""Application-specific exceptions."""

from fastapi import status


class ApplicationError(Exception):
    """Base exception for errors that may be safely exposed to API clients."""

    def __init__(self, *, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class MunicipalityNotFoundError(ApplicationError):
    """Raised when a municipality cannot be located by its business key."""

    def __init__(self, ibge_code: str) -> None:
        super().__init__(
            code="municipality_not_found",
            message=f"Municipality with IBGE code '{ibge_code}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class MunicipalityAlreadyExistsError(ApplicationError):
    """Raised when a municipality business key would be duplicated."""

    def __init__(self, ibge_code: str) -> None:
        super().__init__(
            code="municipality_already_exists",
            message=f"Municipality with IBGE code '{ibge_code}' already exists.",
            status_code=status.HTTP_409_CONFLICT,
        )


class DatabaseUnavailableError(ApplicationError):
    """Raised when a required database dependency cannot be reached."""

    def __init__(self) -> None:
        super().__init__(
            code="database_unavailable",
            message="The database dependency is unavailable.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class UnsupportedImportFileError(ApplicationError):
    """Raised when an upload extension or content type is unsupported."""

    def __init__(self) -> None:
        super().__init__(
            code="unsupported_import_file",
            message="Only CSV and XLSX files are supported.",
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )


class ImportFileTooLargeError(ApplicationError):
    """Raised before processing an upload above the configured limit."""

    def __init__(self, max_size_bytes: int) -> None:
        super().__init__(
            code="import_file_too_large",
            message=f"The upload exceeds the {max_size_bytes} byte limit.",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        )


class ImportProcessingError(ApplicationError):
    """Raised after a failed import attempt has been recorded."""

    def __init__(self, import_id: str, reason: str) -> None:
        super().__init__(
            code="import_processing_failed",
            message=f"Import {import_id} failed: {reason}",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


class FileImportNotFoundError(ApplicationError):
    """Raised when import history cannot be located."""

    def __init__(self, import_id: str) -> None:
        super().__init__(
            code="file_import_not_found",
            message=f"File import '{import_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ResourceNotFoundError(ApplicationError):
    """Raised when a financial-domain resource does not exist."""

    def __init__(self, resource: str, identifier: str) -> None:
        super().__init__(
            code=f"{resource}_not_found",
            message=f"{resource.replace('_', ' ').title()} '{identifier}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ResourceConflictError(ApplicationError):
    """Raised when a business key or financial rule would be violated."""

    def __init__(self, resource: str, message: str) -> None:
        super().__init__(
            code=f"{resource}_conflict",
            message=message,
            status_code=status.HTTP_409_CONFLICT,
        )


class AuthenticationError(ApplicationError):
    def __init__(self, message: str = "Invalid or expired credentials.") -> None:
        super().__init__(
            code="authentication_failed",
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class AuthorizationError(ApplicationError):
    def __init__(self) -> None:
        super().__init__(
            code="permission_denied",
            message="Your access profile does not permit this operation.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class CsrfValidationError(ApplicationError):
    def __init__(self) -> None:
        super().__init__(
            code="csrf_validation_failed",
            message="A valid CSRF token is required for this browser request.",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class RateLimitError(ApplicationError):
    def __init__(self) -> None:
        super().__init__(
            code="rate_limit_exceeded",
            message="Too many login attempts. Try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
