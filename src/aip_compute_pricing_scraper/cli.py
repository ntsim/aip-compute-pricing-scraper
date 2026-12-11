"""Command-line entry point."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from wayback import WaybackClient
from wayback.exceptions import WaybackException

from .csv_store import dated_path, read_rows, write_rows
from .models import PriceRow
from .snapshots import DOCS_URL, fetch_html, fetch_live_html, iter_missing, list_snapshots
from .table_parser import TableParseError, parse_pricing


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape historical AIP compute pricing from Wayback Machine snapshots of the Palantir docs."
    )
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        default=Path("aip_compute_pricing_raw.csv"),
        help="Output CSV path; today's date (yyyy-MM-dd) is appended to the file name.",
    )
    parser.add_argument(
        "--previous",
        type=Path,
        metavar="CSV",
        help="Output of an earlier run. Its rows are kept and only snapshot dates missing from it are scraped.",
    )
    parser.add_argument(
        "--region",
        action="append",
        metavar="REGION",
        help='Only output this Foundry region, e.g. "EU / UK" (case-insensitive). Repeat for several regions.',
    )
    parser.add_argument("--url", default=DOCS_URL, help="Docs page to look up in the Wayback Machine.")
    return parser.parse_args(argv)


def scrape_day(client: WaybackClient, day: date, records: list) -> list[PriceRow]:
    """Parse the latest snapshot of `day`, falling back to earlier ones if it is unusable."""
    errors: list[str] = []
    for record in records:  # latest first
        try:
            cells = parse_pricing(fetch_html(client, record))
        except (TableParseError, WaybackException) as exc:
            errors.append(f"{record.timestamp:%H:%M:%S}: {exc}")
            continue
        return [PriceRow(day, c.model, c.region, c.input_seconds, c.output_seconds) for c in cells]
    raise RuntimeError(f"No usable snapshot on {day}: " + "; ".join(errors))


def filter_regions(rows: list[PriceRow], requested: list[str] | None) -> list[PriceRow]:
    """Keep only rows in the requested regions (all rows if none requested)."""
    if not requested:
        return rows
    available = sorted({r.region for r in rows})
    by_lower = {name.lower(): name for name in available}
    unknown = [r for r in requested if r.strip().lower() not in by_lower]
    if unknown:
        raise SystemExit(f"Unknown region(s) {unknown}. Available: {available}")
    wanted = {by_lower[r.strip().lower()] for r in requested}
    return [r for r in rows if r.region in wanted]


def scrape_today(url: str, today: date) -> list[PriceRow]:
    cells = parse_pricing(fetch_live_html(url))
    return [PriceRow(today, c.model, c.region, c.input_seconds, c.output_seconds) for c in cells]


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    today = date.today()
    # Today's rows always come from the live page, so drop any stale copy from a previous run.
    existing = [r for r in read_rows(args.previous) if r.date != today] if args.previous else []
    covered = {r.date for r in existing} | {today}

    with WaybackClient() as client:
        snapshots = list_snapshots(client, args.url)
        print(f"{len(snapshots)} snapshot dates found; {len(covered & snapshots.keys())} already covered.")

        rows = list(existing)
        failed: list[str] = []
        for day, records in iter_missing(snapshots, covered):
            try:
                day_rows = scrape_day(client, day, records)
            except RuntimeError as exc:
                failed.append(str(exc))
                print(f"  {day}: FAILED", file=sys.stderr)
                continue
            rows.extend(day_rows)
            print(f"  {day}: {len(day_rows)} rows")

    try:
        today_rows = scrape_today(args.url, today)
        rows.extend(today_rows)
        print(f"  {today} (live): {len(today_rows)} rows")
    except (TableParseError, OSError) as exc:
        failed.append(f"Could not scrape today's live page: {exc}")

    rows = filter_regions(rows, args.region)
    rows.sort(key=lambda r: r.date)  # stable: keeps the page's model order within a date
    out = dated_path(args.output, today)
    write_rows(out, rows)
    print(f"Wrote {len(rows)} rows to {out}")

    for message in failed:
        print(f"WARNING: {message}", file=sys.stderr)
    return 1 if failed else 0
