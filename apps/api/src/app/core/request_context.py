"""Request id, structlog context and the access log for every HTTP request (NFR-4).

Runs outermost (around Litestar itself) so unknown routes, middleware failures and handled
errors all get an `X-Request-ID` header and an access-log line.
"""

import re
import time
import uuid
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

import structlog

# Loosely typed on purpose: this wraps `Litestar.__call__`, whose scope is a union of ASGI types.
type AsgiScope = Any
type AsgiMessage = MutableMapping[str, Any]
type AsgiSend = Callable[[Any], Awaitable[None]]

REQUEST_ID_HEADER = "X-Request-ID"
# Inbound ids are echoed into headers and logs, so limit the charset and length.
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def resolve_request_id(inbound: str | None) -> str:
    """Honour a well-formed inbound id, otherwise generate one."""
    if inbound and _VALID_REQUEST_ID.fullmatch(inbound):
        return inbound
    return uuid.uuid4().hex


def current_request_id() -> str | None:
    value = structlog.contextvars.get_contextvars().get("request_id")
    return value if isinstance(value, str) else None


def _inbound_request_id(scope: AsgiScope) -> str | None:
    wanted = REQUEST_ID_HEADER.lower().encode()
    for name, value in scope.get("headers", []):
        if name == wanted:
            return str(value.decode("latin-1"))
    return None


def _user_id(scope: AsgiScope) -> str | None:
    user: Any = scope.get("user")
    user_id = getattr(user, "id", None)
    return str(user_id) if user_id is not None else None


async def run_with_request_context(
    app: Callable[[Any, Any, Any], Awaitable[None]], scope: AsgiScope, receive: Any, send: AsgiSend
) -> None:
    if scope["type"] != "http":
        await app(scope, receive, send)
        return

    request_id = resolve_request_id(_inbound_request_id(scope))
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    status = 500
    started = time.perf_counter()

    async def send_with_request_id(message: AsgiMessage) -> None:
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
            headers = [
                (k, v) for k, v in message.get("headers", []) if k.lower() != b"x-request-id"
            ]
            headers.append((REQUEST_ID_HEADER.lower().encode(), request_id.encode()))
            message = {**message, "headers": headers}
        await send(message)

    try:
        await app(scope, receive, send_with_request_id)
    finally:
        structlog.get_logger("app.access").info(
            "request",
            user_id=_user_id(scope),
            method=scope["method"],
            path=scope["path"],
            status=status,
            duration_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        structlog.contextvars.clear_contextvars()
