import logging
import sys
from typing import TextIO

import structlog

from app.core.config import Settings

_SENSITIVE_KEYS = ("authorization", "cookie", "password", "token", "secret")
REDACTED = "[REDACTED]"


def _redact(value: object) -> object:
    if isinstance(value, dict):
        return {
            k: REDACTED if isinstance(k, str) and _is_sensitive(k) else _redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return [_redact(v) for v in value]
    return value


def _is_sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(word in lowered for word in _SENSITIVE_KEYS)


def redact_sensitive(
    _: object, __: str, event_dict: structlog.typing.EventDict
) -> structlog.typing.EventDict:
    """Mask secrets in any log field (top level or nested) before rendering (NFR-4)."""
    redacted = _redact(event_dict)
    assert isinstance(redacted, dict)  # noqa: S101 - narrows the type; _redact keeps dicts as dicts
    return redacted


_SHARED_PROCESSORS: list[structlog.typing.Processor] = [
    structlog.contextvars.merge_contextvars,
    structlog.stdlib.add_log_level,
    structlog.processors.TimeStamper(fmt="iso"),
    redact_sensitive,
]


class _StdoutHandler(logging.StreamHandler):  # type: ignore[type-arg]  # stdlib generic, unparametrised on purpose
    """Writes to whatever `sys.stdout` is at emit time, so redirects and test capture work."""

    def __init__(self) -> None:
        super().__init__(sys.stdout)

    @property
    def stream(self) -> TextIO:
        return sys.stdout

    @stream.setter
    def stream(self, _: TextIO) -> None:
        """Ignore: the stream is always the live `sys.stdout`."""


def configure_logging(settings: Settings) -> None:
    """Route structlog, stdlib, uvicorn and Litestar logging through one renderer."""
    # JSON needs the traceback as a string; the console renderer pretty-prints `exc_info` itself.
    renderers: list[structlog.typing.Processor] = (
        [structlog.processors.format_exc_info, structlog.processors.JSONRenderer()]
        if settings.log_format == "json"
        else [structlog.dev.ConsoleRenderer()]
    )
    structlog.configure(
        processors=[*_SHARED_PROCESSORS, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    handler = _StdoutHandler()
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=_SHARED_PROCESSORS,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, *renderers],
        )
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "litestar"):
        lg = logging.getLogger(name)
        lg.handlers = []
        lg.propagate = True
