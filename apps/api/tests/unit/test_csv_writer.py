"""CSV encoding: quoting, line endings, BOM and the formula-injection guard (phase 8)."""

import pytest

from app.core.csv_writer import BOM, encode_rows, neutralise


def test_bom_is_utf8_byte_order_mark() -> None:
    assert BOM.encode("utf-8") == b"\xef\xbb\xbf"


def test_rows_end_with_crlf() -> None:
    assert encode_rows([("a", "b"), ("c", "d")]) == "a,b\r\nc,d\r\n"


@pytest.mark.parametrize(
    ("cell", "encoded"),
    [
        ("plain", "plain"),
        ("a,b", '"a,b"'),
        ('say "hi"', '"say ""hi"""'),
        ("line1\nline2", '"line1\nline2"'),
        ("line1\r\nline2", '"line1\r\nline2"'),
        ("Zoë 你好", "Zoë 你好"),
    ],
)
def test_rfc_4180_quoting(cell: str, encoded: str) -> None:
    assert encode_rows([(cell,)]) == f"{encoded}\r\n"


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@", "\t", "\r"])
def test_formula_prefixes_are_neutralised(prefix: str) -> None:
    assert neutralise(f"{prefix}SUM(A1)") == f"'{prefix}SUM(A1)"


@pytest.mark.parametrize("cell", ["", "safe = text", "a+b", "x@y", "'=already quoted"])
def test_safe_cells_are_untouched(cell: str) -> None:
    assert neutralise(cell) == cell


def test_neutralised_cell_is_still_quoted_when_needed() -> None:
    assert encode_rows([('=HYPERLINK("x","y")',)]) == '"\'=HYPERLINK(""x"",""y"")"\r\n'


def test_header_row_is_not_guarded_when_trusted() -> None:
    assert encode_rows([("-a",)], guard=False) == "-a\r\n"
