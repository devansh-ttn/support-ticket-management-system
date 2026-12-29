import json
import logging

import pytest
import structlog

from app.core.config import Settings
from app.core.logging import configure_logging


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
