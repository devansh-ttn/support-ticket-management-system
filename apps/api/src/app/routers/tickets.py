import uuid
from typing import Annotated

from litestar import Controller, delete, get, patch, post, put
from litestar.di import NamedDependency
from litestar.params import Body, FromPath, QueryParameter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.routers.responses import error_responses
from app.schemas.common import Envelope, PagedEnvelope, PageMeta
from app.schemas.ticket import (
    AssigneeUpdate,
    StatusUpdate,
    TicketCreate,
    TicketOut,
    TicketStats,
    TicketUpdate,
)
from app.schemas.ticket_query import DEFAULT_PAGE_SIZE, parse_ticket_query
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
        return Envelope(data=TicketOut.from_ticket(ticket, actor))

    @get(
        "/",
        summary="List Tickets (Visibility Scope, Search, Filters, Pagination)",
        responses=error_responses(401, 422),
    )
    async def list_tickets(
        self,
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
        page: Annotated[int, QueryParameter(ge=1, description="1-based page number")] = 1,
        page_size: Annotated[
            int,
            QueryParameter(
                name="pageSize", ge=1, description="Items per page; values above 100 become 100"
            ),
        ] = DEFAULT_PAGE_SIZE,
        search: Annotated[
            str | None, QueryParameter(description="Case-insensitive match on title or description")
        ] = None,
        status: Annotated[
            list[str] | None, QueryParameter(description="Repeated or comma-separated statuses")
        ] = None,
        priority: Annotated[
            list[str] | None, QueryParameter(description="Repeated or comma-separated priorities")
        ] = None,
    ) -> PagedEnvelope[TicketOut]:
        ticket_filter, page_query = parse_ticket_query(
            page=page, page_size=page_size, search=search, status=status, priority=priority
        )
        tickets, total = await TicketService(db_session).list(actor, ticket_filter, page_query)
        return PagedEnvelope(
            data=[TicketOut.from_ticket(t, actor, count) for t, count in tickets],
            meta=PageMeta(
                page=page_query.number,
                page_size=page_query.size,
                total=total,
                total_pages=page_query.total_pages(total),
            ),
        )

    @get(
        "/stats",
        summary="Ticket Counts by Status and Priority (Visibility Scope)",
        responses=error_responses(401),
    )
    async def stats(
        self,
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[TicketStats]:
        return Envelope(data=await TicketService(db_session).stats(actor))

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
        service = TicketService(db_session)
        ticket = await service.get(actor, ticket_id)
        count = await service.comment_count(ticket.id)
        return Envelope(data=TicketOut.from_ticket(ticket, actor, count))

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
        service = TicketService(db_session)
        ticket = await service.update(actor, ticket_id, data.changes())
        count = await service.comment_count(ticket.id)
        return Envelope(data=TicketOut.from_ticket(ticket, actor, count))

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
        service = TicketService(db_session)
        ticket = await service.assign(actor, ticket_id, data.assigned_to_id)
        count = await service.comment_count(ticket.id)
        return Envelope(data=TicketOut.from_ticket(ticket, actor, count))

    @patch(
        "/{ticket_id:str}/status",
        summary="Change Status (Agent or Admin, State Machine Enforced)",
        responses=error_responses(400, 401, 403, 404, 422),
    )
    async def change_status(
        self,
        ticket_id: FromPath[uuid.UUID],
        data: Annotated[StatusUpdate, Body()],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[TicketOut]:
        service = TicketService(db_session)
        ticket = await service.change_status(actor, ticket_id, data.status)
        count = await service.comment_count(ticket.id)
        return Envelope(data=TicketOut.from_ticket(ticket, actor, count))

    @delete(
        "/{ticket_id:str}",
        summary="Delete a Ticket and Its Comments (Admin Only)",
        responses=error_responses(401, 403, 404, 422),
    )
    async def delete_ticket(
        self,
        ticket_id: FromPath[uuid.UUID],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> None:
        await TicketService(db_session).delete(actor, ticket_id)
