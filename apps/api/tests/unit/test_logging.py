import json
import logging

import pytest
import structlog

from app.core.config import Settings
from app.core.logging import REDACTED, configure_logging


def test_json_log_line(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(Settings(log_format="json", log_level="INFO"))
    structlog.get_logger("smoke").info("hello", key="value")
    logging.getLogger("uvicorn.error").warning("from stdlib")
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert lines[0]["event"] == "hello"
    assert lines[0]["key"] == "value"
    assert lines[0]["level"] == "info"
    assert "timestamp" in lines[0]
    assert lines[1]["event"] == "from stdlib"


def test_sensitive_fields_are_redacted(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(Settings(log_format="json", log_level="INFO"))
    fields = {
        "password": "hunter2-plain",
        "refresh_token": "tok-abc-123",
        "authorization": "Bearer jwt-xyz",
        "headers": {"Cookie": "session=cookie-value", "Accept": "application/json"},
        "secret_key": "shh-secret",
        "email": "visible@example.test",
    }
    structlog.get_logger("smoke").info("login", **fields)
    out = capsys.readouterr().out
    for value in ("hunter2-plain", "tok-abc-123", "jwt-xyz", "cookie-value", "shh-secret"):
        assert value not in out
    line = json.loads(out.splitlines()[0])
    assert line["password"] == REDACTED
    assert line["headers"]["Accept"] == "application/json"
    assert line["email"] == "visible@example.test"


def test_stdlib_logs_are_redacted_too(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(Settings(log_format="json", log_level="INFO"))
    logging.getLogger("uvicorn.error").warning("stdlib", extra={"password": "stdlib-pass-1"})
    assert "stdlib-pass-1" not in capsys.readouterr().out
