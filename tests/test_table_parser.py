import pytest

from aip_compute_pricing_scraper.table_parser import PriceCells, TableParseError, parse_pricing

NEW_LAYOUT = """
<table><tr><th>Model</th><th>Foundry region</th><th>Compute seconds per 10k input tokens</th>
<th>Compute seconds per 10k output tokens</th></tr>
<tr><td><a href="x">Grok-2 ↗</a></td><td>North America</td><td>36</td><td>182</td></tr>
<tr><td></td><td>EU / UK</td><td>31</td><td>154</td></tr>
<tr><td>ada embedding</td><td>North America</td><td>1.68</td><td>N/A</td></tr></table>
"""

# Until mid-2026 the page had an extra provider column.
OLD_LAYOUT = NEW_LAYOUT.replace(
    "<th>Foundry region</th>", "<th>Foundry cloud provider</th><th>Foundry region</th>"
).replace("<td>North America</td>", "<td>AWS</td><td>North America</td>").replace(
    "<td>EU / UK</td>", "<td>AWS</td><td>EU / UK</td>"
)

EXPECTED = [
    PriceCells("Grok-2", "North America", "36", "182"),
    PriceCells("Grok-2", "EU / UK", "31", "154"),
    PriceCells("ada embedding", "North America", "1.68", "N/A"),
]


@pytest.mark.parametrize("html", [NEW_LAYOUT, OLD_LAYOUT], ids=["new", "old-with-provider"])
def test_parses_both_layouts(html: str) -> None:
    assert parse_pricing(html) == EXPECTED


def test_missing_table_raises() -> None:
    with pytest.raises(TableParseError):
        parse_pricing("<table><tr><th>Other</th></tr></table>")


def test_ragged_row_raises() -> None:
    with pytest.raises(TableParseError):
        parse_pricing(NEW_LAYOUT.replace("<td>182</td>", ""))
