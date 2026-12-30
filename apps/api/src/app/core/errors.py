"""Domain errors and the handlers that map every error onto the response envelope."""

from typing import Any

from litestar import Request, Response
from litestar.exceptions import HTTPException, ValidationException
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_401_UNAUTHORIZED,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_422_UNPROCESSABLE_ENTITY,
)

from app.schemas.common import ErrorBody, ErrorEnvelope


class AppError(Exception):
    """Raised in services; global handlers turn it into an HTTP error."""

    status_code = 500
    code = "INTERNAL_ERROR"
    message = "Unexpected error"

    def __init__(self, message: str | None = None, *, details: object | None = None) -> None:
        super().__init__(message or self.message)
        self.message = message or self.message
        self.details = details


class InvalidStatusTransitionError(AppError):
    status_code = HTTP_400_BAD_REQUEST
    code = "INVALID_STATUS_TRANSITION"
    message = "This status change is not allowed"


class UnauthenticatedError(AppError):
    status_code = HTTP_401_UNAUTHORIZED
    code = "UNAUTHENTICATED"
    message = "Authentication required"


class InvalidCredentialsError(AppError):
    status_code = HTTP_401_UNAUTHORIZED
    code = "INVALID_CREDENTIALS"
    message = "Invalid email or password"


class ForbiddenError(AppError):
    status_code = HTTP_403_FORBIDDEN
    code = "FORBIDDEN"
    message = "You do not have permission to do this"


class NotFoundError(AppError):
    status_code = HTTP_404_NOT_FOUND
    code = "NOT_FOUND"
    message = "Not found"


class ConflictError(AppError):
    status_code = HTTP_409_CONFLICT
    code = "CONFLICT"
    message = "Conflict"


class EmailAlreadyRegisteredError(ConflictError):
    code = "EMAIL_ALREADY_REGISTERED"
    message = "An account with this email already exists"


class TicketNotEditableError(ConflictError):
    code = "TICKET_NOT_EDITABLE"
    message = "Closed or cancelled tickets cannot be edited"


def _envelope(status_code: int, code: str, message: str, details: object | None) -> Response[Any]:
    body = ErrorEnvelope(error=ErrorBody(code=code, message=message, details=details))
    return Response(body.model_dump(), status_code=status_code)


def handle_app_error(_: Request[Any, Any, Any], exc: AppError) -> Response[Any]:
    return _envelope(exc.status_code, exc.code, exc.message, exc.details)


def _field_errors(exc: ValidationException) -> list[dict[str, str]]:
    """Reduce Litestar's validation payload to `{field, message}`. Never echoes input values."""
    errors: list[dict[str, str]] = []
    for item in exc.extra if isinstance(exc.extra, list) else []:
        if isinstance(item, dict):
            errors.append(
                {"field": str(item.get("key", "")), "message": str(item.get("message", "Invalid"))}
            )
    return errors


def handle_validation_error(_: Request[Any, Any, Any], exc: ValidationException) -> Response[Any]:
    return _envelope(
        HTTP_422_UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Request validation failed",
        _field_errors(exc),
    )


_STATUS_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    429: "RATE_LIMITED",
}


def handle_http_exception(_: Request[Any, Any, Any], exc: HTTPException) -> Response[Any]:
    code = _STATUS_CODES.get(
        exc.status_code, "INTERNAL_ERROR" if exc.status_code >= 500 else "ERROR"
    )
    # Framework messages for 5xx may carry internals; client errors are safe to show.
    message = exc.detail if exc.status_code < 500 else "Unexpected error"
    response = _envelope(exc.status_code, code, message, None)
    response.headers.update(exc.headers or {})
    return response


EXCEPTION_HANDLERS: dict[int | type[Exception], Any] = {
    AppError: handle_app_error,
    ValidationException: handle_validation_error,
    HTTPException: handle_http_exception,
}
