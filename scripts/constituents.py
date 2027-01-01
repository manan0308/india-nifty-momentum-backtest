#!/usr/bin/env python3
"""Query historical Nifty 500 membership using a pinned base plus dated NSE changes."""
import argparse
import calendar
import csv
import hashlib
import io
import json
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = json.loads((ROOT / "dataset/nifty500_2026.json").read_text())
START = date(2013, 4, 30)
END = date.fromisoformat(LEDGER["end"])
NAME = "nifty500_membership.parquet"
FIELDS = ("symbol", "isin", "entry_date", "exit_date", "exit_reason")


def members(rows, day):
    if not START <= day <= END:
        raise ValueError(f"Select a date between {START} and {END}.")
    key = day.isoformat()
    return [r for r in rows if r["entry_date"] <= key and (not r["exit_date"] or key < r["exit_date"])]


def identities(rows, day):
    active = members(rows, day)
    lookup = {row["symbol"]: row["isin"] for row in active}
    if len(lookup) != len(active):
        raise ValueError(f"Concurrent membership for the same symbol on {day}")
    return lookup


def intervals_digest(rows):
    """Content check independent of the local Parquet encoder version."""
    ordered = sorted(rows, key=lambda r: (r["symbol"], r["entry_date"]))
    text = "".join(",".join(row[k] or "" for k in FIELDS) + "\n" for row in ordered)
    return hashlib.sha256(text.encode()).hexdigest()


def identity_digest(lookup):
    text = "".join(f"{k},{lookup[k]}\n" for k in sorted(lookup))
    return hashlib.sha256(text.encode()).hexdigest()


def apply_events(base, events):
    """Replay a ledger once. An inconsistent or missing exit must fail closed."""
    rows = [dict(row) for row in base]
    previous = START
    for event in events:
        key = event["effective"]
        day = date.fromisoformat(key)
        if not previous < day <= END:
            raise ValueError(f"Unexpected event date {key}")
        previous = day
        active = identities(rows, day)
        for symbol, isin in event["remove"].items():
            if symbol not in active or active.pop(symbol) != isin:
                raise ValueError(f"Missing or different outgoing {symbol} on {key}")
            target, = (r for r in members(rows, day) if r["symbol"] == symbol)
            if target["exit_date"] or target["entry_date"] >= key:
                raise ValueError(f"Would overwrite an existing boundary for {symbol} on {key}")
            target.update(exit_date=key, exit_reason=event["reason"])
        for symbol, isin in event["add"].items():
            if symbol in active or (not isin and not symbol.startswith("DUMMY")):
                raise ValueError(f"Duplicate or invalid incoming {symbol} on {key}")
            rows.append(dict(symbol=symbol, isin=isin, entry_date=key, exit_date=None, exit_reason=None))
        if len(identities(rows, day)) != event["count"]:
            raise ValueError(f"Unexpected constituent count on {key}")
    return sorted(rows, key=lambda r: (r["symbol"], r["entry_date"]))


def load(path):
    import pyarrow.parquet as parquet

    manifest = json.loads((ROOT / "dataset/manifest.json").read_text())
    entry = next(item for item in manifest["files"] if item["path"] == NAME)
    if not path.is_file():
        raise SystemExit(f"Missing {NAME}. Run python3 scripts/install_dataset.py first or pass --input.")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest == entry["sha256"] == LEDGER["base_sha256"]:
        rows = apply_events(parquet.read_table(path).to_pylist(), LEDGER["events"])
    elif digest == LEDGER["parquet"]["sha256"]:
        rows = parquet.read_table(path).to_pylist()
    else:
        raise SystemExit("Supply the original August membership file or the verified December export.")
    if len(rows) != LEDGER["rows"] or intervals_digest(rows) != LEDGER["intervals_sha256"]:
        raise ValueError("Reconstructed intervals do not match the reviewed set.")
    if identity_digest(identities(rows, END)) != LEDGER["membership_sha256"]:
        raise ValueError("Year-end symbols or ISINs differ from the reviewed NSE list.")
    return rows


def verify_nse(rows, path):
    """Compare against a saved NSE Indices constituent list, never a later universe."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        records = list(csv.DictReader(stream))
    expected = {r["Symbol"]: r["ISIN Code"] for r in records}
    if len(expected) != len(records) or expected != identities(rows, END):
        raise ValueError("Saved constituent list differs from the 31 December 2026 universe.")


def verify_bhavcopies(rows, folder):
    """Cross-check identifiers only. Trading on a day does not imply index inclusion."""
    spec = LEDGER["session_audit"]
    checked = 0
    days = []
    for path in sorted(folder.glob("2026-??-??.zip")):
        if not spec["start"] <= path.stem <= LEDGER["end"]:
            continue
        day = date.fromisoformat(path.stem)
        with zipfile.ZipFile(path) as archive:
            member, = [x for x in archive.namelist() if x.lower().endswith(".csv")]
            with archive.open(member) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="latin1"))
                traded = {(r["TckrSymb"], r["ISIN"]) for r in reader
                          if r["TradDt"] == path.stem and r["SctySrs"] in ("EQ", "BE", "BZ", "RR")}
        required = {(s, i) for s, i in identities(rows, day).items() if not s.startswith("DUMMY")}
        missing = required - traded
        if missing:
            raise ValueError(f"Unexpected or missing symbol/ISIN on {day} — {sorted(missing)}")
        days.append(path.stem)
        checked += len(required)
    stamp = hashlib.sha256("\n".join(days).encode()).hexdigest()
    if stamp != spec["sessions_sha256"] or checked != spec["checks"] or len(days) != spec["sessions"]:
        raise ValueError("Bhavcopy coverage differs from the recorded session audit.")
    return len(days), checked


def write_parquet(rows, path, base):
    import pyarrow as pa
    import pyarrow.parquet as parquet

    if path.exists() or path.is_symlink():
        raise ValueError("Choose a new Parquet output path. Existing files are preserved.")
    table = pa.Table.from_pylist(rows, schema=parquet.read_schema(base))
    # The reader and the offline explorer both verify the exact Parquet file.
    # Different encoders can produce different bytes for identical intervals.
    buffer = io.BytesIO()
    parquet.write_table(table, buffer, compression="zstd")
    payload = buffer.getvalue()
    expected = LEDGER["parquet"]
    if hashlib.sha256(payload).hexdigest() != expected["sha256"]:
        raise ValueError(
            f"Could not reproduce the verified December export with PyArrow {pa.__version__}. "
            f"Use pyarrow=={expected['pyarrow']} or query the original August file directly."
        )
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("xb") as stream:
        stream.write(payload)


def write_members(rows, day, stream):
    # Keep future exits and exit reasons out of historical selections.
    selection = sorted(members(rows, day), key=lambda r: r["symbol"])
    writer = csv.DictWriter(stream, fieldnames=FIELDS[:3], extrasaction="ignore")
    writer.writeheader()
    for row in selection:
        if row.get("isin") == "nan":
            row = {**row, "isin": ""}
        writer.writerow(row)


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
    parser.add_argument("--input", type=Path, default=ROOT / "data/db" / NAME, help="Original August membership file or the verified December export.")
    parser.add_argument("--verify-nse", type=Path, help="Check a saved year-end NSE Indices constituent CSV.")
    parser.add_argument("--verify-bhavcopies", type=Path, help="Folder of NSE UDiFF YYYY-MM-DD.zip files.")
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--on", type=date.fromisoformat, help="YYYY-MM-DD. Write the day's symbols, ISINs and entry dates.")
    output.add_argument("--html", type=Path, help="Build a self-contained comparison of month-end symbol counts.")
    output.add_argument("--parquet", type=Path, help="Save all extended intervals, including future exits, to a new file.")
    args = parser.parse_args()
    try:
        rows = load(args.input)
        if args.verify_nse:
            verify_nse(rows, args.verify_nse)
            print("Year-end identities verified.", file=sys.stderr)
        if args.verify_bhavcopies:
            days, checks = verify_bhavcopies(rows, args.verify_bhavcopies)
            print(f"{checks:,} identifiers verified on {days} trading sessions.", file=sys.stderr)
        if args.on:
            write_members(rows, args.on, sys.stdout)
        elif args.parquet:
            write_parquet(rows, args.parquet, args.input)
            print(args.parquet)
        else:
            template = Path(__file__).with_name("constituents.html").read_text()
            args.html.parent.mkdir(exist_ok=True, parents=True)
            args.html.write_text(template.replace("__COUNTS__", json.dumps(aggregates(rows), separators=(",", ":"))))
            print(args.html)
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
