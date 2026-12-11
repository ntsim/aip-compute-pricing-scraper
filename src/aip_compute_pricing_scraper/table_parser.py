"""Parse the compute-translation table out of a (possibly historical) docs page.

The page layout has changed over time (e.g. an extra "Foundry cloud provider"
column existed until mid-2026), so columns are located by header name rather
than by position, and unknown columns are ignored.
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser

COLUMN_HEADERS = {
    "model": "Model",
    "region": "Foundry region",
    "input": "Compute seconds per 10k input tokens",
    "output": "Compute seconds per 10k output tokens",
}


class TableParseError(RuntimeError):
    """Raised when the pricing table cannot be found or is malformed."""


@dataclass(frozen=True)
class PriceCells:
    model: str
    region: str
    input_seconds: str
    output_seconds: str


class _TableCollector(HTMLParser):
    """Collects every <table> as a list of rows of whitespace-normalised cell text."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.tables[-1].append(self._row)
            self._row = None


def parse_pricing(html: str) -> list[PriceCells]:
    """Return one `PriceCells` per table row, with merged model cells filled down."""
    collector = _TableCollector()
    collector.feed(html)

    required = set(COLUMN_HEADERS.values())
    for table in collector.tables:
        if table and required <= set(table[0]):
            return _extract_rows(table)
    raise TableParseError("Pricing table not found; page layout may have changed.")


def _extract_rows(table: list[list[str]]) -> list[PriceCells]:
    header = table[0]
    index = {key: header.index(name) for key, name in COLUMN_HEADERS.items()}

    rows: list[PriceCells] = []
    model = ""
    for cells in table[1:]:
        if len(cells) != len(header):
            raise TableParseError(f"Unexpected row shape: {cells}")
        # External links on the page carry a trailing arrow; blank means "same as above".
        name = cells[index["model"]].removesuffix("↗").strip()
        if name:
            model = name
        rows.append(
            PriceCells(
                model=model,
                region=cells[index["region"]],
                input_seconds=cells[index["input"]],
                output_seconds=cells[index["output"]],
            )
        )
    if not rows:
        raise TableParseError("Pricing table has no data rows.")
    return rows
