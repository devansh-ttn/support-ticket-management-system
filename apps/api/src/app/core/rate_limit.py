from typing import Any

from litestar import Request
from litestar.middleware.base import DefineMiddleware
from litestar.middleware.rate_limit import RateLimitConfig

from app.core.config import Settings

_THROTTLED_PATHS = frozenset({"/api/v1/auth/login", "/api/v1/auth/register"})


def _is_throttled(request: Request[Any, Any, Any]) -> bool:
    return request.method == "POST" and request.url.path in _THROTTLED_PATHS


def build_rate_limit_middleware(settings: Settings) -> DefineMiddleware:
    """Brute-force protection for login and register, per client IP (NFR-3)."""
    config = RateLimitConfig(
        rate_limit=("minute", settings.auth_rate_limit_per_minute),
        check_throttle_handler=_is_throttled,
    )
    return config.middleware
