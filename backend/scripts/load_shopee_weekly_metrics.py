"""Turn the local Shopee shop export into weekly metrics JSON.

The real export stays outside the repository (mentor's rule). Point the
script at it with --input or the SHOPEE_STATS_XLSX environment variable,
and choose where the JSON goes with --output. Nothing is written unless
--output is given.

Example:
    python scripts/load_shopee_weekly_metrics.py \
        --input ~/data/pusaka-shopee.xlsx --output /tmp/weekly-metrics.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.ai.weekly_metrics_loader import DEFAULT_SHEET, load_weekly_metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=None,
                        help="path to the Shopee .xlsx export (outside the repo); "
                             "defaults to the SHOPEE_STATS_XLSX environment variable")
    parser.add_argument("--sheet", default=DEFAULT_SHEET)
    parser.add_argument("--output", type=Path, default=None,
                        help="where to write the JSON; printed to stdout if omitted")
    args = parser.parse_args()

    result = load_weekly_metrics(args.input, args.sheet)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {len(result['weeks'])} weeks from {result['days']} days "
              f"to {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
