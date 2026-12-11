"""Reading previous output and writing the dated CSV."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from .models import CSV_HEADER, PriceRow


def dated_path(path: Path, today: date) -> Path:
    """Append `_yyyy-MM-dd` to the file name, before the suffix."""
    return path.with_name(f"{path.stem}_{today:%Y-%m-%d}{path.suffix}")


def read_rows(path: Path) -> list[PriceRow]:
    """Load rows from a CSV written by this tool."""
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != CSV_HEADER:
            raise ValueError(
                f"{path} does not look like output of this script "
                f"(expected columns {CSV_HEADER}, got {reader.fieldnames})."
            )
        return [
            PriceRow(
                date=date.fromisoformat(r["date"]),
                model=r["model"],
                region=r["region"],
                input_seconds=r["compute_seconds_per_10k_input_tokens"],
                output_seconds=r["compute_seconds_per_10k_output_tokens"],
            )
            for r in reader
        ]


def write_rows(path: Path, rows: list[PriceRow]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADER)
        writer.writerows(r.as_csv() for r in rows)
