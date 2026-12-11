from datetime import date

import pytest

from aip_compute_pricing_scraper.cli import filter_regions
from aip_compute_pricing_scraper.models import PriceRow

ROWS = [
    PriceRow(date(2026, 1, 1), "A", "EU / UK", "1", "2"),
    PriceRow(date(2026, 1, 1), "A", "North America", "3", "4"),
]


def test_no_region_keeps_everything() -> None:
    assert filter_regions(ROWS, None) == ROWS


def test_region_filter_is_case_insensitive_and_repeatable() -> None:
    assert filter_regions(ROWS, ["eu / uk"]) == [ROWS[0]]
    assert filter_regions(ROWS, ["eu / uk", "North America"]) == ROWS


def test_unknown_region_exits_with_available_list() -> None:
    with pytest.raises(SystemExit, match="Available"):
        filter_regions(ROWS, ["Mars"])
