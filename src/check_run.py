"""Coverage check for the daily run. Exits non-zero (red run, GitHub sends the
usual failure mail) when the marketplace prices did not really come in, even
though scrape.py itself finished.

  python3 src/check_run.py run-summary.json   # after a live run
  python3 src/check_run.py --scraped-today    # exit 0 if pricing.db already
                                               # has a snapshot from today (UTC)
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_SHARE = 0.5
# Firecrawl answers 401 for a wrong/removed key and 402 when credits are used up.
KEY_OR_CREDIT_ERRORS = ("HTTP Error 401", "HTTP Error 402")


def problems(summary):
    found = []
    total = summary.get("total") or 0
    ok = summary.get("ok") or 0
    errors = summary.get("fetch_errors") or []
    if any(code in e for e in errors for code in KEY_OR_CREDIT_ERRORS):
        found.append("Firecrawl refused the key or has no credits left "
                     "(HTTP 401/402). Check the FIRECRAWL_API_KEY secret and the "
                     "account's credits.")
    if total and ok < total * MIN_SHARE:
        found.append(f"only {ok} of {total} marketplace prices came in")
    if total == 0:
        found.append("no active marketplace matches were scraped")
    return found


def scraped_today(db_path=ROOT / "pricing.db"):
    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT COUNT(*) FROM snapshots WHERE date(scraped_at) = date('now')"
    ).fetchone()
    return row[0] > 0


def main(argv):
    if len(argv) >= 2 and argv[1] == "--scraped-today":
        return 0 if scraped_today() else 1
    path = Path(argv[1]) if len(argv) >= 2 else ROOT / "run-summary.json"
    if not path.exists():
        print(f"::error::no run summary at {path}; the scrape step did not finish")
        return 1
    found = problems(json.loads(path.read_text()))
    for msg in found:
        print(f"::error::{msg}")
    if not found:
        print("coverage ok")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
