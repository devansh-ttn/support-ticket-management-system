from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class Envelope[T](BaseModel):
    success: bool = True
    data: T


class PageMeta(BaseModel):
    """Pagination meta, camelCase on the wire (`pageSize`, `totalPages`)."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page: int
    page_size: int
    total: int
    total_pages: int


class PagedEnvelope[T](BaseModel):
    success: bool = True
    data: list[T]
    meta: PageMeta


class ErrorBody(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    code: str
    message: str
    details: object | None = None
    request_id: str | None = None


class ErrorEnvelope(BaseModel):
    success: bool = False
    error: ErrorBody


class HealthStatus(BaseModel):
    status: str
