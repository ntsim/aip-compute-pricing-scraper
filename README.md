# aip-compute-pricing-scraper

Scrapes the AIP compute-translation table from the Palantir Foundry docs across
all Wayback Machine snapshots. One row per date/model/region; if a date has several
snapshots, the latest is used (dates are UTC).

```bash
./run.sh [output.csv] [--previous earlier_run.csv] [--region "EU / UK"]
```

`run.sh` is a thin wrapper around `uv run` and works from any directory
(relative paths resolve against your current directory), e.g.
`~/Development/personal/aip-compute-pricing-scraper/run.sh out.csv`.
Equivalent without the wrapper: `uv run aip-compute-pricing-scraper ...` from the repo.

Optional: install the command globally so it is on your PATH.

```bash
uv tool install --editable .     # then: aip-compute-pricing-scraper ...
uv tool uninstall aip-compute-pricing-scraper
```

An editable install records the repo's absolute path, so reinstall it if the repo moves.

- Output name gets the run date appended: `aip_compute_pricing_raw_2026-12-11.csv`.
- `--previous` keeps that file's rows and only scrapes snapshot dates missing from it.
- Columns are located by header name, so layout changes (e.g. the old "Foundry cloud
  provider" column, which is dropped) don't break parsing.

Tests: `uv run pytest`

Today's data is scraped from the live page (not Wayback) and always replaces any
rows for today in `--previous`. Use `--region "EU / UK"` (repeatable, case-insensitive)
to filter the output. Note a region-filtered CSV used as `--previous` will not contain
the other regions for its dates.
