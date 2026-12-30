from collections.abc import Awaitable, Callable
from typing import Any

from litestar.datastructures import MutableScopeHeaders

# Loosely typed on purpose, like `request_context`: this wraps `Litestar.__call__`.
type AsgiSend = Callable[[Any], Awaitable[None]]

# The API only returns JSON and CSV, so nothing may load or frame from it.
_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "cache-control": "no-store",
}
_API_CSP = "default-src 'none'; frame-ancestors 'none'"


async def run_with_security_headers(
    call_next: Callable[[Any, Any, Any], Awaitable[None]], scope: Any, receive: Any, send: AsgiSend
) -> None:
    """Add baseline security headers to every HTTP response, errors and 404s included (NFR-3).

    Wraps the whole app (like the request context) because Litestar middleware does not see
    unmatched routes. HSTS is set by the TLS-terminating proxy. The strict CSP is skipped for
    the OpenAPI docs routes, which only exist outside production and need inline scripts.
    """
    if scope["type"] != "http":
        await call_next(scope, receive, send)
        return
    csp = not scope["path"].startswith("/schema")

    async def send_with_headers(message: Any) -> None:
        if message["type"] == "http.response.start":
            headers = MutableScopeHeaders.from_message(message)
            for name, value in _HEADERS.items():
                headers.setdefault(name, value)
            if csp:
                headers.setdefault("content-security-policy", _API_CSP)
        await send(message)

    await call_next(scope, receive, send_with_headers)
