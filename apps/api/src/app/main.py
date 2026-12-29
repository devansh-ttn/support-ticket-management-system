from litestar import Litestar, Router

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.routers.health import HealthController


def create_app(settings: Settings | None = None) -> Litestar:
    settings = settings or get_settings()
    configure_logging(settings)
    api_v1 = Router(path="/api/v1", route_handlers=[HealthController])
    return Litestar(route_handlers=[api_v1], logging_config=None)


app = create_app()
