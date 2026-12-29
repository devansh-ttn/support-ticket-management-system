from litestar import Controller, get

from app.schemas.common import Envelope, HealthStatus


class HealthController(Controller):
    path = "/health"

    @get("/", summary="Liveness probe")
    async def liveness(self) -> Envelope[HealthStatus]:
        return Envelope(data=HealthStatus(status="ok"))
