"""Find and download Wayback Machine snapshots of the docs page."""

from __future__ import annotations

import urllib.request
from collections.abc import Iterator
from datetime import date

from wayback import CdxRecord, Mode, WaybackClient

DOCS_URL = "https://www.palantir.com/docs/foundry/aip/aip-compute-usage"


def snapshot_date(record: CdxRecord) -> date:
    """Calendar date (UTC) of a snapshot."""
    return record.timestamp.date()


def list_snapshots(client: WaybackClient, url: str = DOCS_URL) -> dict[date, list[CdxRecord]]:
    """Successful HTML captures of exactly `url`, grouped by date, latest first.

    The CDX index also holds redirects, error pages and captures of URL variants
    (trailing slash, apex domain), none of which contain the table.
    """
    by_date: dict[date, list[CdxRecord]] = {}
    for record in client.search(url, match_type="exact"):
        if record.statuscode == 200 and record.mimetype == "text/html" and record.original == url:
            by_date.setdefault(snapshot_date(record), []).append(record)
    for records in by_date.values():
        records.sort(key=lambda r: r.timestamp, reverse=True)
    return by_date


def fetch_html(client: WaybackClient, record: CdxRecord) -> str:
    """Download the page exactly as archived (no Wayback toolbar or link rewriting)."""
    memento = client.get_memento(record, mode=Mode.original)
    return memento.content.decode("utf-8", errors="replace")


def fetch_live_html(url: str = DOCS_URL) -> str:
    """Download the current version of the page straight from palantir.com."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def iter_missing(
    snapshots: dict[date, list[CdxRecord]], covered: set[date]
) -> Iterator[tuple[date, list[CdxRecord]]]:
    """Snapshot dates not already in `covered`, oldest first."""
    for day in sorted(snapshots.keys() - covered):
        yield day, snapshots[day]
