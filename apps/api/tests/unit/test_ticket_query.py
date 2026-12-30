import pytest
from litestar.exceptions import ValidationException

from app.models.ticket import TicketPriority, TicketStatus
from app.repositories.ticket import escape_like
from app.schemas.ticket_query import MAX_PAGE_SIZE, Page, parse_ticket_query


@pytest.mark.parametrize(
    ("raw", "escaped"),
    [
        ("plain", "plain"),
        ("100%", "100\\%"),
        ("a_b", "a\\_b"),
        ("back\\slash", "back\\\\slash"),
        ("%_\\", "\\%\\_\\\\"),
    ],
)
def test_escape_like_neutralises_wildcards(raw: str, escaped: str) -> None:
    assert escape_like(raw) == escaped


def test_page_size_is_capped_not_rejected() -> None:
    _, page = parse_ticket_query(page=1, page_size=500, search=None, status=None, priority=None)
    assert page.size == MAX_PAGE_SIZE


def test_page_offset_and_total_pages() -> None:
    page = Page(number=3, size=10)
    assert page.offset == 20
    assert page.total_pages(0) == 0
    assert page.total_pages(21) == 3
    assert page.total_pages(30) == 3


def test_filters_accept_repeated_and_comma_separated_values_without_duplicates() -> None:
    ticket_filter, _ = parse_ticket_query(
        page=1,
        page_size=50,
        search="  printer  ",
        status=["open,in_progress", "open"],
        priority=["high", " urgent "],
    )
    assert ticket_filter.search == "printer"
    assert ticket_filter.statuses == (TicketStatus.OPEN, TicketStatus.IN_PROGRESS)
    assert ticket_filter.priorities == (TicketPriority.HIGH, TicketPriority.URGENT)


def test_blank_search_means_no_search() -> None:
    ticket_filter, _ = parse_ticket_query(
        page=1, page_size=50, search="   ", status=None, priority=None
    )
    assert ticket_filter.search is None


def test_unknown_values_are_reported_per_field() -> None:
    with pytest.raises(ValidationException) as raised:
        parse_ticket_query(page=1, page_size=50, search=None, status=["nope"], priority=["x"])
    keys = {item["key"] for item in raised.value.extra}  # type: ignore[union-attr,index]  # extra is a list of dicts here
    assert keys == {"status", "priority"}
