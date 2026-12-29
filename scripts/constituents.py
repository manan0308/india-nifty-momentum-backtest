#!/usr/bin/env python3
"""Read the frozen Nifty 500 intervals. Build an aggregate-only explorer or list a day's symbols."""
import argparse
import calendar
import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = date(2013, 4, 30)
END = date(2026, 8, 7)
NAME = "nifty500_membership.parquet"


def load(path):
    import pyarrow.parquet as parquet

    manifest = json.loads((ROOT / "dataset/manifest.json").read_text())
    entry = next(item for item in manifest["files"] if item["path"] == NAME)
    if not path.is_file():
        raise SystemExit(f"Missing {NAME}. Run python3 scripts/install_dataset.py first or pass --input.")
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise SystemExit("Membership file differs from the published generation. Please check the input.")
    return parquet.read_table(path).to_pylist()


def members(rows, day):
    if not START <= day <= END:
        raise ValueError(f"Select a date between {START} and {END}.")
    key = day.isoformat()
    return [r for r in rows if r["entry_date"] <= key and (not r["exit_date"] or key < r["exit_date"])]


def aggregates(rows):
    dates = []
    for year in range(START.year, END.year + 1):
        for month in range(1, 13):
            day = date(year, month, calendar.monthrange(year, month)[1])
            if START <= day < END:
                dates.append(day)
    dates.append(END)
    sets = [{row["symbol"] for row in members(rows, day)} for day in dates]
    return {
        "dates": [day.isoformat() for day in dates],
        "sizes": [len(s) for s in sets],
        "common": [[len(s & earlier) for earlier in sets[:i + 1]] for i, s in enumerate(sets)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/db" / NAME)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--on", type=date.fromisoformat, help="YYYY-MM-DD. Write matching intervals as CSV.")
    output.add_argument("--html", type=Path, help="Build a self-contained comparison of month-end symbol counts.")
    args = parser.parse_args()
    rows = load(args.input)
    if args.on:
        try:
            result = members(rows, args.on)
        except ValueError as error:
            parser.error(str(error))
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(sorted(result, key=lambda r: r["symbol"]))
    else:
        template = Path(__file__).with_name("constituents.html").read_text()
        args.html.parent.mkdir(exist_ok=True, parents=True)
        args.html.write_text(template.replace("__COUNTS__", json.dumps(aggregates(rows), separators=(",", ":"))))
        print(args.html)


if __name__ == "__main__":
    main()
