"""Fetch Loto Libanais draws from lldj.com and keep loto_results.csv up to date.

The update is incremental: only draws missing from the CSV (new ones, or gaps
left by an earlier failed run) are requested.
"""

import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.lldj.com/en/LatestResults/Loto"
DRAW_URL = BASE_URL + "?draw={}"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; loto-libanais-data/1.0)"}
MAX_BALL = 42

RAW_CSV = Path("loto_results.csv")
RAW_FIELDS = [
    "draw_number",
    "date",
    "ball1",
    "ball2",
    "ball3",
    "ball4",
    "ball5",
    "ball6",
    "ball7",
    "url",
]

# Draw numbers dropped because the source shows a copy of another draw.
# Kept on record so they are documented and not re-fetched on every run.
REMOVED_CSV = Path("removed_duplicates.csv")
REMOVED_FIELDS = ["draw_number", "date", "copy_of"]

# Known wrong dates on the source pages (e.g. day and month swapped in 2005),
# with the corrected date. Applied on every update, including --full.
CORRECTIONS_CSV = Path("date_corrections.csv")

DRAW_RE = re.compile(r"Draw\s+(\d+)\s+On\s+(\d{2}/\d{2}/\d{4})")


class ScrapeError(RuntimeError):
    pass


def _get(url, attempts=4):
    """GET with retries. Returns the response, or None on a 4xx/5xx for that page."""
    last_exc = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                return r
            # The site answers 500 for draws that don't exist yet.
            if r.status_code in (404, 500) and i >= 1:
                return None
        except requests.RequestException as exc:
            last_exc = exc
        time.sleep(2**i)
    if last_exc:
        raise ScrapeError(f"{url}: {last_exc}")
    return None


def latest_draw_number():
    r = _get(BASE_URL)
    if r is None:
        raise ScrapeError("Could not load the latest results page")
    m = DRAW_RE.search(BeautifulSoup(r.text, "html.parser").get_text(" "))
    if not m:
        raise ScrapeError("Latest results page has no draw number (markup changed?)")
    return int(m.group(1))


def parse_draw(draw_no):
    """Return one draw as a dict, or None if the page has no valid result."""
    url = DRAW_URL.format(draw_no)
    r = _get(url)
    if r is None:
        return None
    soup = BeautifulSoup(r.text, "html.parser")

    header = soup.select_one("span.draw")
    m = DRAW_RE.search(header.get_text(" ")) if header else None
    if not m or int(m.group(1)) != draw_no:
        return None
    date_text = m.group(2)

    balls = []
    ul = soup.select_one("ul.ballslist")
    for li in ul.select("li") if ul else []:
        cm = re.search(r"\bball-(\d{1,2})\b", " ".join(li.get("class", [])))
        if cm:
            balls.append(int(cm.group(1)))

    if len(balls) != 7 or not all(1 <= b <= MAX_BALL for b in balls) or len(set(balls)) != 7:
        return None

    row = {"draw_number": draw_no, "date": date_text, "url": url}
    row.update({f"ball{i + 1}": b for i, b in enumerate(balls)})
    return row


def _read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: int(r["draw_number"])))


def load_rows(path=RAW_CSV):
    rows = _read_csv(path)
    for r in rows:
        r["draw_number"] = int(r["draw_number"])
        for i in range(1, 8):
            r[f"ball{i}"] = int(r[f"ball{i}"])
    return rows


def load_removed(path=REMOVED_CSV):
    return {int(r["draw_number"]): r for r in _read_csv(path)}


def load_corrections(path=CORRECTIONS_CSV):
    return {int(r["draw_number"]): r for r in _read_csv(path)}


def apply_corrections(rows, corrections=None, log=print):
    """Replace known-bad source dates with the corrected ones."""
    corrections = load_corrections() if corrections is None else corrections
    for r in rows:
        fix = corrections.get(r["draw_number"])
        if not fix or r["date"] == fix["date"]:
            continue
        if r["date"] == fix["source_date"]:
            r["date"] = fix["date"]
        else:
            log(
                f"  draw {r['draw_number']}: source date is now {r['date']}, "
                f"expected {fix['source_date']}; correction not applied"
            )
    return rows


def remove_duplicates(rows, removed=None):
    """Drop rows that exactly copy an earlier draw (same date and same 7 balls).

    The source site fills a few draw numbers with a copy of a neighbouring
    result (e.g. draws 380-388 all show draw 379 from 17/08/2006). Only the
    first row is kept; the copies are recorded in `removed`.
    Returns (kept_rows, removed) where removed maps draw_number -> record.
    """
    removed = dict(removed or {})
    seen, kept = {}, []
    for r in sorted(rows, key=lambda r: r["draw_number"]):
        key = (r["date"],) + tuple(r[f"ball{i}"] for i in range(1, 8))
        if key in seen:
            removed[r["draw_number"]] = {
                "draw_number": r["draw_number"],
                "date": r["date"],
                "copy_of": seen[key],
            }
        else:
            seen[key] = r["draw_number"]
            kept.append(r)
    return kept, removed


def save_rows(rows, removed, path=RAW_CSV, removed_path=REMOVED_CSV):
    _write_csv(path, RAW_FIELDS, rows)
    _write_csv(removed_path, REMOVED_FIELDS, removed.values())


def update(full=False, delay=0.3, log=print):
    """Fetch missing draws. Returns (rows, new_draw_numbers, failed_draw_numbers)."""
    rows = [] if full else load_rows()
    removed = {} if full else load_removed()
    have = {r["draw_number"] for r in rows} | set(removed)
    latest = latest_draw_number()
    missing = [n for n in range(1, latest + 1) if n not in have]
    log(
        f"Latest draw on lldj.com: {latest}. In CSV: {len(rows)} "
        f"(+{len(removed)} removed duplicates). To fetch: {len(missing)}."
    )

    new, failed = [], []
    for n in missing:
        row = parse_draw(n)
        if row:
            rows.append(row)
            new.append(n)
            log(f"  draw {n} ({row['date']}) ok")
        else:
            failed.append(n)
            log(f"  draw {n} FAILED")
        time.sleep(delay)

    apply_corrections(rows, log=log)
    rows, removed_now = remove_duplicates(rows, removed)
    for n in sorted(set(removed_now) - set(removed)):
        log(f"  draw {n} is a copy of draw {removed_now[n]['copy_of']}, removed")
    save_rows(rows, removed_now)
    return rows, new, failed
