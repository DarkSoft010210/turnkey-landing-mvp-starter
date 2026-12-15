"""Run locally after submitting test requests to the workshop API."""

import argparse
import sqlite3
from pathlib import Path

from src.furniture import export_requests

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db", type=Path, default=Path("data/workshop.sqlite3"))
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    try:
        count = export_requests(args.db, args.output)
    except (OSError, sqlite3.Error) as exc:
        cli.error(str(exc))
    print(f"{count} workshop requests exported")
