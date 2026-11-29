"""Integrity checks for the published data files.

Run by CI on every push and pull request, and by the update workflow before
it commits anything, so a bad scrape can never land in the repository.

    python validate.py      # exits 1 and lists every problem found
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path

from scraper import (
    CORRECTIONS_CSV,
    MAX_BALL,
    RAW_CSV,
    RAW_FIELDS,
    REMOVED_CSV,
    REMOVED_FIELDS,
    load_corrections,
    load_removed,
    load_rows,
)
from stats import CLEAN_CSV, FREQ_CSV, SUMMARY_JSON

CLEAN_FIELDS = ["draw_number", "date", "weekday", "n1", "n2", "n3", "n4", "n5", "n6", "bonus"]


def _header(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return next(csv.reader(f), [])


def check_raw(errors):
    if _header(RAW_CSV) != RAW_FIELDS:
        errors.append(f"{RAW_CSV}: unexpected header {_header(RAW_CSV)}")
        return []
    rows = load_rows()
    if not rows:
        errors.append(f"{RAW_CSV}: no rows")
        return rows

    numbers = [r["draw_number"] for r in rows]
    if numbers != sorted(numbers):
        errors.append(f"{RAW_CSV}: rows are not sorted by draw_number")
    if len(numbers) != len(set(numbers)):
        errors.append(f"{RAW_CSV}: draw_number values are not unique")

    prev_date, seen = None, {}
    for r in sorted(rows, key=lambda r: r["draw_number"]):
        n = r["draw_number"]
        balls = [r[f"ball{i}"] for i in range(1, 8)]
        if not all(1 <= b <= MAX_BALL for b in balls):
            errors.append(f"draw {n}: ball out of range 1..{MAX_BALL}: {balls}")
        if len(set(balls)) != 7:
            errors.append(f"draw {n}: repeated ball within the draw: {balls}")
        try:
            d = datetime.strptime(r["date"], "%d/%m/%Y").date()
        except ValueError:
            errors.append(f"draw {n}: bad date {r['date']!r}")
            continue
        if prev_date and d < prev_date:
            errors.append(f"draw {n}: date {d} is earlier than the previous draw ({prev_date})")
        prev_date = d
        if not r["url"].endswith(f"draw={n}"):
            errors.append(f"draw {n}: url does not point at this draw")
        key = (r["date"], *balls)
        if key in seen:
            errors.append(f"draw {n}: exact copy of draw {seen[key]} (should be in {REMOVED_CSV})")
        seen[key] = n
    return rows


def check_removed(rows, errors):
    if REMOVED_CSV.exists() and _header(REMOVED_CSV) != REMOVED_FIELDS:
        errors.append(f"{REMOVED_CSV}: unexpected header {_header(REMOVED_CSV)}")
        return
    removed = load_removed()
    by_number = {r["draw_number"]: r for r in rows}
    for n, rec in removed.items():
        if n in by_number:
            errors.append(f"draw {n} is both in {RAW_CSV} and in {REMOVED_CSV}")
        orig = by_number.get(int(rec["copy_of"]))
        if orig is None:
            errors.append(f"{REMOVED_CSV}: draw {n} copies draw {rec['copy_of']}, which is missing")
        elif orig["date"] != rec["date"]:
            errors.append(f"{REMOVED_CSV}: draw {n} date {rec['date']} differs from original {orig['date']}")
    if rows:
        covered = set(by_number) | set(removed)
        gaps = sorted(set(range(1, max(by_number) + 1)) - covered)
        if gaps:
            errors.append(f"missing draw numbers (not in either file): {gaps[:20]}")


def check_corrections(rows, errors):
    by_number = {r["draw_number"]: r for r in rows}
    for n, fix in load_corrections().items():
        row = by_number.get(n)
        if row is None:
            errors.append(f"{CORRECTIONS_CSV}: draw {n} is not in {RAW_CSV}")
        elif row["date"] != fix["date"]:
            errors.append(f"draw {n}: date {row['date']} but {CORRECTIONS_CSV} says {fix['date']}")


def check_clean(rows, errors):
    if _header(CLEAN_CSV) != CLEAN_FIELDS:
        errors.append(f"{CLEAN_CSV}: unexpected header {_header(CLEAN_CSV)}")
        return
    with CLEAN_CSV.open(newline="", encoding="utf-8") as f:
        clean = list(csv.DictReader(f))
    if len(clean) != len(rows):
        errors.append(f"{CLEAN_CSV} has {len(clean)} rows but {RAW_CSV} has {len(rows)}")
        return
    for c, r in zip(clean, sorted(rows, key=lambda r: r["draw_number"]), strict=True):
        main = sorted(r[f"ball{i}"] for i in range(1, 7))
        if (
            int(c["draw_number"]) != r["draw_number"]
            or [int(c[f"n{i}"]) for i in range(1, 7)] != main
            or int(c["bonus"]) != r["ball7"]
            or c["date"] != datetime.strptime(r["date"], "%d/%m/%Y").date().isoformat()
        ):
            errors.append(f"{CLEAN_CSV}: draw {r['draw_number']} does not match {RAW_CSV}")
            break


def check_stats(rows, errors):
    with FREQ_CSV.open(newline="", encoding="utf-8") as f:
        freq = list(csv.DictReader(f))
    if [int(x["number"]) for x in freq] != list(range(1, MAX_BALL + 1)):
        errors.append(f"{FREQ_CSV}: should list numbers 1..{MAX_BALL} once each")
    elif sum(int(x["times_drawn"]) for x in freq) != 6 * len(rows):
        errors.append(f"{FREQ_CSV}: counts don't add up to 6 x {len(rows)} draws")

    summary = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))
    if rows and summary["latest_draw"]["draw_number"] != max(r["draw_number"] for r in rows):
        errors.append(f"{SUMMARY_JSON}: latest_draw is out of date")
    if summary["draws"] != len(rows):
        errors.append(f"{SUMMARY_JSON}: draw count {summary['draws']} != {len(rows)}")


def validate():
    errors = []
    rows = check_raw(errors)
    check_removed(rows, errors)
    check_corrections(rows, errors)
    check_clean(rows, errors)
    check_stats(rows, errors)
    return errors


def main():
    errors = validate()
    if errors:
        print(f"Data validation failed ({len(errors)} problem(s)):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print("Data validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
