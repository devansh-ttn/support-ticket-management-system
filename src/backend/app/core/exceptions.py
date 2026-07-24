"""Shared domain exceptions and structured error payloads."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base application error with HTTP mapping metadata."""

    def __init__(
        self,
        detail: str,
        *,
        status_code: int = 400,
        code: str | None = None,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        self.detail = detail
        self.status_code = status_code
        self.code = code
        self.errors = errors or []
        super().__init__(detail)


class NotFoundError(AppError):
    """Resource was not found."""

    def __init__(self, detail: str, *, code: str = "NOT_FOUND") -> None:
        super().__init__(detail, status_code=404, code=code)
