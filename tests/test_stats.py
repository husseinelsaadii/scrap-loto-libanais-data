import math

import pytest

import stats


def test_combinations():
    assert stats.COMBOS == 5_245_786


def test_share_probabilities_sum_to_one():
    assert sum(stats.p_share(k) for k in range(7)) == pytest.approx(1.0)
    assert stats.p_share(6) == pytest.approx(1 / stats.COMBOS)


@pytest.mark.parametrize(
    "x, df, p",
    [
        (56.942, 41, 0.05),  # textbook critical value
        (3.841, 1, 0.05),
        (6.635, 1, 0.01),
        (18.307, 10, 0.05),
    ],
)
def test_chi2_sf_matches_critical_values(x, df, p):
    assert stats.chi2_sf(x, df) == pytest.approx(p, abs=5e-4)


def test_birthday_maths():
    assert stats.p_no_repeat(1) == 1.0
    n = stats.draws_until_even_odds()
    assert 1 - stats.p_no_repeat(n) >= 0.5 > 1 - stats.p_no_repeat(n - 1)
    assert n == pytest.approx(math.sqrt(2 * stats.COMBOS * math.log(2)), rel=0.01)


def test_compute_on_tiny_dataset(monkeypatch):
    monkeypatch.setattr(stats, "load_removed", lambda: {})
    rows = []
    for n, balls in enumerate([[1, 2, 3, 4, 5, 6, 7], [1, 2, 3, 4, 5, 8, 9], [10, 11, 12, 13, 14, 15, 16]], 1):
        r = {"draw_number": n, "date": f"0{n}/01/2020", "url": ""}
        r.update({f"ball{i + 1}": b for i, b in enumerate(balls)})
        rows.append(r)
    s = stats.compute(rows)
    assert s["draws"] == 3
    assert s["repeats"] == {}
    assert {o["shared"]: o["observed"] for o in s["overlap"]}[5] == 1
    assert sum(x["times_drawn"] for x in s["numbers"]) == 18
