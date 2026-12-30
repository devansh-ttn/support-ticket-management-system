import uuid
from typing import Annotated

from litestar import Controller, get, patch, post, put
from litestar.di import NamedDependency
from litestar.params import Body, FromPath
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.routers.responses import error_responses
from app.schemas.common import Envelope
from app.schemas.ticket import AssigneeUpdate, TicketCreate, TicketOut, TicketUpdate
from app.services.ticket import TicketService


class TicketController(Controller):
    path = "/tickets"
    tags = ["Tickets"]

    @post(
        "/",
        summary="Create a Ticket (Open, Unassigned, Creator From the Token)",
        responses=error_responses(401, 422),
    )
    async def create(
        self,
        data: Annotated[TicketCreate, Body()],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[TicketOut]:
        ticket = await TicketService(db_session).create(actor, data)
        return Envelope(data=TicketOut.from_ticket(ticket))

    @get(
        "/{ticket_id:str}",
        summary="Ticket Detail (404 When Not Visible)",
        responses=error_responses(401, 404, 422),
    )
    async def get_one(
        self,
        ticket_id: FromPath[uuid.UUID],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[TicketOut]:
        ticket = await TicketService(db_session).get(actor, ticket_id)
        return Envelope(data=TicketOut.from_ticket(ticket))

    @patch(
        "/{ticket_id:str}",
        summary="Update Title, Description or Priority",
        responses=error_responses(401, 403, 404, 409, 422),
    )
    async def update(
        self,
        ticket_id: FromPath[uuid.UUID],
        data: Annotated[TicketUpdate, Body()],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[TicketOut]:
        ticket = await TicketService(db_session).update(actor, ticket_id, data.changes())
        return Envelope(data=TicketOut.from_ticket(ticket))

    @put(
        "/{ticket_id:str}/assignee",
        summary="Assign, Reassign or Unassign (Null) a Ticket",
        responses=error_responses(401, 403, 404, 409, 422),
    )
    async def assign(
        self,
        ticket_id: FromPath[uuid.UUID],
        data: Annotated[AssigneeUpdate, Body()],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[TicketOut]:
        ticket = await TicketService(db_session).assign(actor, ticket_id, data.assigned_to_id)
        return Envelope(data=TicketOut.from_ticket(ticket))
