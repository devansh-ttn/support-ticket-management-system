from litestar import Controller, Response, get
from litestar.di import NamedDependency
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.request_context import current_request_id
from app.routers.responses import error_responses
from app.schemas.common import Envelope, ErrorBody, ErrorEnvelope, HealthStatus
from app.services.health import HealthService


class HealthController(Controller):
    path = "/health"
    tags = ["Health"]

    @get("/", summary="Liveness Probe")
    async def liveness(self) -> Envelope[HealthStatus]:
        return Envelope(data=HealthStatus(status="ok"))

    @get(
        "/ready", summary="Readiness Probe (Database Connectivity)", responses=error_responses(503)
    )
    async def readiness(
        self, db_session: NamedDependency[AsyncSession]
    ) -> Response[Envelope[HealthStatus] | ErrorEnvelope]:
        if await HealthService(db_session).is_database_ready():
            return Response(Envelope(data=HealthStatus(status="ready")))
        return Response(
            ErrorEnvelope(
                error=ErrorBody(
                    code="SERVICE_UNAVAILABLE",
                    message="Database unavailable",
                    details=None,
                    request_id=current_request_id(),
                )
            ),
            status_code=503,
        )
