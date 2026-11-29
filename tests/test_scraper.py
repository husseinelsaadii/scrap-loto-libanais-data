"""Scraper tests. No network: the HTTP layer is replaced with fixed pages."""

import pytest

import scraper


def page(draw, date, balls):
    items = "".join(
        f'<li class="ball big {"extraball " if i == 6 else ""}ball-{b}">{b}</li>' for i, b in enumerate(balls)
    )
    return (
        f'<div class="drawinfobox"><span class="draw">Results of '
        f'<span class="yellow">Draw {draw} On {date}</span></span></div>'
        f'<ul class="list ballslist pseudoclear">{items}</ul>'
        f'<ul class="list pickballslist"><li>1</li><li>2</li></ul>'
    )


class FakeResponse:
    def __init__(self, text):
        self.text = text
        self.status_code = 200


@pytest.fixture
def site(monkeypatch):
    """A fake lldj.com: maps draw number -> page HTML (None means HTTP 500)."""
    pages = {}

    def fake_get(url, attempts=4):
        if url == scraper.BASE_URL:
            return FakeResponse(pages[max(pages)])
        html = pages.get(int(url.rsplit("=", 1)[1]))
        return FakeResponse(html) if html else None

    monkeypatch.setattr(scraper, "_get", fake_get)
    monkeypatch.setattr(scraper.time, "sleep", lambda s: None)
    return pages


def test_parse_valid_draw(site):
    site[2470] = page(2470, "26/11/2026", [5, 12, 15, 22, 29, 30, 31])
    row = scraper.parse_draw(2470)
    assert row["draw_number"] == 2470
    assert row["date"] == "26/11/2026"
    assert [row[f"ball{i}"] for i in range(1, 8)] == [5, 12, 15, 22, 29, 30, 31]
    assert row["url"].endswith("draw=2470")


def test_ignores_pick_list_outside_results(site):
    site[1] = page(1, "12/09/2002", [7, 25, 11, 8, 20, 32, 30])
    assert scraper.parse_draw(1)["ball7"] == 30


@pytest.mark.parametrize(
    "html",
    [
        page(99, "01/01/2020", [1, 2, 3, 4, 5, 6, 7]),  # page shows another draw
        page(10, "01/01/2020", [1, 2, 3, 4, 5, 6]),  # only 6 balls
        page(10, "01/01/2020", [1, 2, 3, 4, 5, 6, 43]),  # out of range
        page(10, "01/01/2020", [1, 2, 3, 4, 5, 6, 6]),  # repeated ball
        "<html>maintenance</html>",
    ],
)
def test_rejects_invalid_pages(site, html):
    site[10] = html
    assert scraper.parse_draw(10) is None


def test_missing_page_returns_none(site):
    assert scraper.parse_draw(12345) is None


def row(n, date, balls):
    r = {"draw_number": n, "date": date, "url": f"x?draw={n}"}
    r.update({f"ball{i + 1}": b for i, b in enumerate(balls)})
    return r


def test_remove_duplicates_keeps_first_and_records_copies():
    a = [1, 2, 3, 4, 5, 6, 7]
    rows = [row(3, "02/01/2020", a), row(1, "01/01/2020", a), row(2, "01/01/2020", a)]
    kept, removed = scraper.remove_duplicates(rows)
    assert [r["draw_number"] for r in kept] == [1, 3]  # same balls, different date: real draw
    assert removed == {2: {"draw_number": 2, "date": "01/01/2020", "copy_of": 1}}


def test_apply_corrections_only_when_source_date_matches():
    fixes = {5: {"draw_number": "5", "source_date": "07/02/2005", "date": "02/07/2005"}}
    good = [row(5, "07/02/2005", [1, 2, 3, 4, 5, 6, 7])]
    changed = [row(5, "09/09/2009", [1, 2, 3, 4, 5, 6, 7])]
    scraper.apply_corrections(good, fixes, log=lambda m: None)
    scraper.apply_corrections(changed, fixes, log=lambda m: None)
    assert good[0]["date"] == "02/07/2005"
    assert changed[0]["date"] == "09/09/2009"


def test_update_fetches_gaps_and_new_draws_but_not_removed(site, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for n in range(1, 6):
        site[n] = page(n, f"0{n}/01/2020", [n, 10, 11, 12, 13, 14, 15])
    site[6] = page(6, "05/01/2020", [5, 10, 11, 12, 13, 14, 15])  # copy of draw 5

    rows, new, failed = scraper.update(log=lambda m: None)
    assert new == [1, 2, 3, 4, 5, 6] and failed == []
    assert [r["draw_number"] for r in rows] == [1, 2, 3, 4, 5]
    assert set(scraper.load_removed()) == {6}

    # Second run: nothing to do, the removed copy is not fetched again.
    _, new, failed = scraper.update(log=lambda m: None)
    assert new == [] and failed == []

    # A gap (e.g. a failed earlier run) is filled on the next run.
    kept = [r for r in scraper.load_rows() if r["draw_number"] != 3]
    scraper.save_rows(kept, scraper.load_removed())
    site[7] = page(7, "09/01/2020", [7, 10, 11, 12, 13, 14, 15])
    _, new, _ = scraper.update(log=lambda m: None)
    assert new == [3, 7]


def test_update_reports_failed_draws(site, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    site[1] = page(1, "01/01/2020", [1, 2, 3, 4, 5, 6, 7])
    site[2] = "<html>broken</html>"
    site[3] = page(3, "03/01/2020", [3, 4, 5, 6, 7, 8, 9])
    rows, new, failed = scraper.update(log=lambda m: None)
    assert new == [1, 3] and failed == [2]
