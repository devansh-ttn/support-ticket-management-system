import uuid
from typing import Annotated

from litestar import Controller, get, post
from litestar.di import NamedDependency
from litestar.params import Body, FromPath, QueryParameter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.routers.responses import error_responses
from app.schemas.comment import CommentCreate, CommentOut
from app.schemas.common import Envelope, PagedEnvelope, PageMeta
from app.schemas.ticket_query import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page
from app.services.comment import CommentService


class CommentController(Controller):
    path = "/tickets/{ticket_id:str}/comments"
    tags = ["Comments"]

    @get(
        "/",
        summary="List a Ticket's Comments (Oldest First, Paginated)",
        responses=error_responses(401, 404, 422),
    )
    async def list_comments(
        self,
        ticket_id: FromPath[uuid.UUID],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
        page: Annotated[int, QueryParameter(ge=1, description="1-based page number")] = 1,
        page_size: Annotated[
            int,
            QueryParameter(
                name="pageSize", ge=1, description="Items per page; values above 100 become 100"
            ),
        ] = DEFAULT_PAGE_SIZE,
    ) -> PagedEnvelope[CommentOut]:
        page_query = Page(number=page, size=min(page_size, MAX_PAGE_SIZE))
        rows, total = await CommentService(db_session).list(actor, ticket_id, page_query)
        return PagedEnvelope(
            data=[CommentOut.from_row(row) for row in rows],
            meta=PageMeta(
                page=page_query.number,
                page_size=page_query.size,
                total=total,
                total_pages=page_query.total_pages(total),
            ),
        )

    @post(
        "/",
        summary="Add a Comment (Author From the Token)",
        responses=error_responses(401, 404, 422),
    )
    async def add_comment(
        self,
        ticket_id: FromPath[uuid.UUID],
        data: Annotated[CommentCreate, Body()],
        actor: NamedDependency[Actor],
        db_session: NamedDependency[AsyncSession],
    ) -> Envelope[CommentOut]:
        row = await CommentService(db_session).add(actor, ticket_id, data)
        return Envelope(data=CommentOut.from_row(row))
