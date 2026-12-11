from datetime import date, datetime, timezone
from types import SimpleNamespace

from aip_compute_pricing_scraper.snapshots import DOCS_URL, iter_missing, list_snapshots


def rec(ts: str, status: int = 200, mime: str = "text/html", url: str = DOCS_URL):
    return SimpleNamespace(
        timestamp=datetime.strptime(ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc),
        statuscode=status,
        mimetype=mime,
        original=url,
    )


class FakeClient:
    def __init__(self, records):
        self.records = records

    def search(self, url, match_type):
        return iter(self.records)


def test_groups_by_date_latest_first_and_drops_non_pages() -> None:
    client = FakeClient(
        [
            rec("20260101080000"),
            rec("20260101200000"),
            rec("20260101200001", status=302, mime="unk"),
            rec("20260101200002", url=DOCS_URL + "/"),
            rec("20260102000000", status=421, mime="text/plain"),
        ]
    )
    snaps = list_snapshots(client)
    assert list(snaps) == [date(2026, 1, 1)]
    assert [r.timestamp.hour for r in snaps[date(2026, 1, 1)]] == [20, 8]


def test_iter_missing_skips_covered_dates() -> None:
    snaps = {date(2026, 1, 3): ["c"], date(2026, 1, 1): ["a"], date(2026, 1, 2): ["b"]}
    assert [d for d, _ in iter_missing(snaps, {date(2026, 1, 2)})] == [date(2026, 1, 1), date(2026, 1, 3)]
