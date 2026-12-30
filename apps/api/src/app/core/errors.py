"""Domain errors and the handlers that map every error onto the response envelope."""

from typing import Any

import structlog
from litestar import Request, Response
from litestar.exceptions import HTTPException, ValidationException
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_401_UNAUTHORIZED,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_422_UNPROCESSABLE_ENTITY,
    HTTP_500_INTERNAL_SERVER_ERROR,
    HTTP_501_NOT_IMPLEMENTED,
)
from sqlalchemy.exc import IntegrityError

from app.core.request_context import current_request_id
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


class NotImplementedAppError(AppError):
    status_code = HTTP_501_NOT_IMPLEMENTED
    code = "NOT_IMPLEMENTED"
    message = "Not implemented"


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
    error = ErrorBody(code=code, message=message, details=details, request_id=current_request_id())
    return Response(ErrorEnvelope(error=error).model_dump(by_alias=True), status_code=status_code)


def handle_app_error(_: Request[Any, Any, Any], exc: AppError) -> Response[Any]:
    return _envelope(exc.status_code, exc.code, exc.message, exc.details)


_ERROR_TYPES = {"Field required": "missing", "Extra inputs are not permitted": "extra_forbidden"}


def _error_type(message: str) -> str:
    return _ERROR_TYPES.get(message, "invalid")


def _field_errors(exc: ValidationException) -> list[dict[str, str]]:
    """Reduce Litestar's validation payload to `{field, message, type}`.

    Never echoes input values. Litestar only exposes the key and message, so `type` is a stable
    category derived from the message: `missing`, `extra_forbidden` or `invalid`.
    """
    errors: list[dict[str, str]] = []
    for item in exc.extra if isinstance(exc.extra, list) else []:
        if isinstance(item, dict):
            errors.append(
                {
                    "field": str(item.get("key", "")),
                    "message": str(item.get("message", "Invalid")),
                    "type": _error_type(str(item.get("message", ""))),
                }
            )
    return errors


def handle_validation_error(_: Request[Any, Any, Any], exc: ValidationException) -> Response[Any]:
    return _envelope(
        HTTP_422_UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Request validation failed",
        _field_errors(exc),
    )


_UNIQUE_VIOLATION = "23505"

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
    if exc.status_code >= 500:
        structlog.get_logger().error("http_exception", status=exc.status_code, exc_info=exc)
    response = _envelope(exc.status_code, code, message, None)
    response.headers.update(exc.headers or {})
    return response


def handle_integrity_error(request: Request[Any, Any, Any], exc: IntegrityError) -> Response[Any]:
    """A unique-constraint race becomes 409. Any other integrity failure is a server bug."""
    if getattr(exc.orig, "sqlstate", None) == _UNIQUE_VIOLATION:
        return _envelope(HTTP_409_CONFLICT, "CONFLICT", "Resource already exists", None)
    return handle_unexpected_error(request, exc)


def handle_unexpected_error(_: Request[Any, Any, Any], exc: Exception) -> Response[Any]:
    """Catch-all: log the traceback server-side only; the client gets a generic body."""
    structlog.get_logger().error("unhandled_exception", exc_info=exc)
    return _envelope(HTTP_500_INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "Unexpected error", None)


EXCEPTION_HANDLERS: dict[int | type[Exception], Any] = {
    AppError: handle_app_error,
    ValidationException: handle_validation_error,
    HTTPException: handle_http_exception,
    IntegrityError: handle_integrity_error,
    HTTP_500_INTERNAL_SERVER_ERROR: handle_unexpected_error,
}
