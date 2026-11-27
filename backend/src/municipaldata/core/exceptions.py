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
