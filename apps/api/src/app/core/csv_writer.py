"""CSV encoding for exports: RFC 4180 quoting, UTF-8 BOM, CRLF, formula-injection guard."""

import csv
import io
from collections.abc import Iterable, Sequence

BOM = "\ufeff"
# A cell starting with one of these can be run as a formula by Excel / Sheets (CSV injection).
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def neutralise(cell: str) -> str:
    """Prefix a risky cell with `'` so spreadsheets read it as text. This changes the value."""
    return f"'{cell}" if cell.startswith(_FORMULA_PREFIXES) else cell


def encode_rows(rows: Iterable[Sequence[str]], *, guard: bool = True) -> str:
    """Rows as CSV text with `\\r\\n` endings. `guard=False` is for the trusted header row."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    for row in rows:
        writer.writerow([neutralise(cell) for cell in row] if guard else row)
    return buffer.getvalue()
