#!/usr/bin/env bash
# Runs the scraper via uv from any directory; all arguments are passed through.
# Relative output/--previous paths resolve against your current directory.
set -euo pipefail
exec uv run --project "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" aip-compute-pricing-scraper "$@"
