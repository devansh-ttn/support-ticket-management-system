"""FastAPI application entrypoint."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError

logger = structlog.get_logger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name, debug=settings.debug)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


def _error_body(
    detail: str,
    *,
    code: str | None = None,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {"detail": detail, "code": code, "errors": errors or []}


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    """Map domain AppError instances to the standard error envelope."""
    logger.warning("app_error", detail=exc.detail, code=exc.code, status=exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(exc.detail, code=exc.code, errors=exc.errors),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    """Normalize FastAPI HTTPException payloads."""
    detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    logger.warning("http_exception", detail=detail, status=exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(detail, code="HTTP_ERROR"),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return Pydantic validation failures as 422 with structured errors."""
    errors = [{"loc": list(err["loc"]), "msg": err["msg"], "type": err["type"]} for err in exc.errors()]
    logger.info("validation_error", errors=errors)
    return JSONResponse(
        status_code=422,
        content=_error_body("Validation failed", code="VALIDATION_ERROR", errors=errors),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler for unexpected server errors."""
    logger.exception("unhandled_exception", error=str(exc))
    return JSONResponse(
        status_code=500,
        content=_error_body("Internal server error", code="INTERNAL_ERROR"),
    )


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe for local and container checks."""
    return {"status": "ok"}
