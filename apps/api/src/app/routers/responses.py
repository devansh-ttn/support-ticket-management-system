from litestar.openapi.datastructures import ResponseSpec

from app.schemas.common import ErrorEnvelope

_DESCRIPTIONS = {
    400: "Bad Request",
    401: "Unauthenticated",
    403: "Forbidden",
    404: "Not Found",
    409: "Conflict",
    422: "Validation Error",
    429: "Rate Limited",
    503: "Service Unavailable",
}


def error_responses(*statuses: int) -> dict[int, ResponseSpec]:
    """OpenAPI error responses, all using the standard `ErrorEnvelope` body."""
    return {
        status: ResponseSpec(data_container=ErrorEnvelope, description=_DESCRIPTIONS[status])
        for status in statuses
    }
