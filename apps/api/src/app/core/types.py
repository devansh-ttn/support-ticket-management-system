from typing import Any

from litestar.connection import ASGIConnection

type AnyConnection = ASGIConnection[Any, Any, Any, Any]
