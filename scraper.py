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
    "draw_number", "date",
    "ball1", "ball2", "ball3", "ball4", "ball5", "ball6", "ball7",
    "url", "duplicate_of",
]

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
        time.sleep(2 ** i)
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

    row = {"draw_number": draw_no, "date": date_text, "url": url, "duplicate_of": ""}
    row.update({f"ball{i + 1}": b for i, b in enumerate(balls)})
    return row


def load_rows(path=RAW_CSV):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["draw_number"] = int(r["draw_number"])
        for i in range(1, 8):
            r[f"ball{i}"] = int(r[f"ball{i}"])
        r.setdefault("duplicate_of", "")
    return rows


def mark_duplicates(rows):
    """Flag rows that are copies of an earlier row (same date and same 7 balls).

    The source site fills a few draw numbers with a copy of a neighbouring
    result (e.g. draws 379-388 all show the 17/08/2006 draw). Those rows are
    kept so the CSV mirrors the source, but `duplicate_of` points at the
    original and the statistics skip them.
    """
    seen = {}
    for r in sorted(rows, key=lambda r: r["draw_number"]):
        key = (r["date"],) + tuple(r[f"ball{i}"] for i in range(1, 8))
        r["duplicate_of"] = seen.get(key, "")
        seen.setdefault(key, r["draw_number"])
    return rows


def save_rows(rows, path=RAW_CSV):
    rows = sorted(rows, key=lambda r: r["draw_number"])
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RAW_FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def update(full=False, delay=0.3, log=print):
    """Fetch missing draws. Returns (rows, new_draw_numbers, failed_draw_numbers)."""
    rows = [] if full else load_rows()
    have = {r["draw_number"] for r in rows}
    latest = latest_draw_number()
    missing = [n for n in range(1, latest + 1) if n not in have]
    log(f"Latest draw on lldj.com: {latest}. In CSV: {len(have)}. To fetch: {len(missing)}.")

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

    mark_duplicates(rows)
    save_rows(rows)
    return rows, new, failed
