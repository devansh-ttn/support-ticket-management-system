"""Handlers that map library errors onto the envelope (phase 9)."""

import json
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.errors import (
    NotImplementedAppError,
    handle_app_error,
    handle_integrity_error,
)


class _DbError(Exception):
    def __init__(self, sqlstate: str) -> None:
        super().__init__("duplicate key value violates unique constraint users_email_key")
        self.sqlstate = sqlstate


def _body(response: Any) -> dict[str, Any]:
    data: dict[str, Any] = response.content
    return data


def test_unique_violation_maps_to_409_without_sql() -> None:
    exc = IntegrityError("INSERT INTO users ...", {"email": "x"}, _DbError("23505"))
    response = handle_integrity_error(None, exc)  # type: ignore[arg-type]  # request unused
    assert response.status_code == 409
    error = _body(response)["error"]
    assert error["code"] == "CONFLICT"
    assert "INSERT" not in json.dumps(_body(response))


def test_other_integrity_errors_are_generic_500() -> None:
    exc = IntegrityError("INSERT INTO tickets ...", {}, _DbError("23503"))
    response = handle_integrity_error(None, exc)  # type: ignore[arg-type]  # request unused
    assert response.status_code == 500
    assert _body(response)["error"]["code"] == "INTERNAL_ERROR"
    assert "INSERT" not in json.dumps(_body(response))


def test_not_implemented_error_is_501() -> None:
    response = handle_app_error(None, NotImplementedAppError())  # type: ignore[arg-type]
    assert response.status_code == 501
    assert _body(response)["error"]["code"] == "NOT_IMPLEMENTED"


@pytest.mark.parametrize("sqlstate", ["23505"])
def test_unique_violation_state_constant(sqlstate: str) -> None:
    from app.core.errors import _UNIQUE_VIOLATION  # noqa: PLC0415

    assert sqlstate == _UNIQUE_VIOLATION
