"""Shared data types for the scraper."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

CSV_HEADER = [
    "date",
    "model",
    "region",
    "compute_seconds_per_10k_input_tokens",
    "compute_seconds_per_10k_output_tokens",
]


@dataclass(frozen=True)
class PriceRow:
    """One model/region price as shown on a single day's snapshot."""

    date: date
    model: str
    region: str
    input_seconds: str
    output_seconds: str

    def as_csv(self) -> list[str]:
        return [self.date.isoformat(), self.model, self.region, self.input_seconds, self.output_seconds]
