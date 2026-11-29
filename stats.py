"""Build the derived CSVs, the chart and the live statistics in README.md."""

import csv
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from scraper import MAX_BALL, load_removed, load_rows

PICK = 6
COMBOS = math.comb(MAX_BALL, PICK)  # 5,245,786
DRAWS_PER_YEAR = 104  # Monday + Thursday

CLEAN_CSV = Path("loto_results_clean.csv")
FREQ_CSV = Path("stats/number_frequency.csv")
SUMMARY_JSON = Path("stats/summary.json")
CHART_SVG = Path("assets/frequency.svg")
README = Path("README.md")
REPO = "husseinelsaadii/scrap-loto-libanais-data"


# ---------------------------------------------------------------- maths ----


def chi2_sf(x, k):
    """Survival function of the chi-square distribution (upper tail p-value)."""
    a, x = k / 2.0, x / 2.0
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:  # series for P, return 1 - P
        term = total = 1.0 / a
        ap = a
        for _ in range(1000):
            ap += 1
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return 1.0 - total * math.exp(-x + a * math.log(x) - gln)
    # continued fraction for Q
    b = x + 1 - a
    c = 1 / 1e-300
    d = 1 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def p_share(k):
    """Probability that two random 6/42 combinations share exactly k numbers."""
    return math.comb(PICK, k) * math.comb(MAX_BALL - PICK, PICK - k) / COMBOS


def p_no_repeat(n):
    """Probability that n independent draws are all different combinations."""
    return math.exp(sum(math.log1p(-i / COMBOS) for i in range(n)))


def draws_until_even_odds():
    """Smallest n where P(at least one repeated combination) >= 50%."""
    n = int(math.sqrt(2 * COMBOS * math.log(2)))
    while 1 - p_no_repeat(n) < 0.5:
        n += 1
    while 1 - p_no_repeat(n - 1) >= 0.5:
        n -= 1
    return n


# ----------------------------------------------------------------- data ----


def clean_draws(rows):
    out = []
    for r in sorted(rows, key=lambda r: r["draw_number"]):
        main = sorted(r[f"ball{i}"] for i in range(1, 7))
        d = datetime.strptime(r["date"], "%d/%m/%Y").date()
        out.append({"draw": r["draw_number"], "date": d, "main": main, "bonus": r["ball7"]})
    return out


def compute(rows):
    raw_n = len(rows)
    draws = clean_draws(rows)
    n = len(draws)
    removed = load_removed()

    combos = Counter(tuple(d["main"]) for d in draws)
    repeats = {c: k for c, k in combos.items() if k > 1}

    # Pairwise overlap between every two draws, via bitmasks.
    masks = [sum(1 << b for b in d["main"]) for d in draws]
    overlap = Counter()
    best5 = []
    for i in range(n):
        mi = masks[i]
        for j in range(i + 1, n):
            k = (mi & masks[j]).bit_count()
            overlap[k] += 1
            if k == 5 and len(best5) < 3:
                best5.append((draws[i], draws[j]))
    pairs = n * (n - 1) // 2
    overlap_table = [
        {"shared": k, "observed": overlap.get(k, 0), "expected": pairs * p_share(k)} for k in range(PICK + 1)
    ]

    freq = Counter(b for d in draws for b in d["main"])
    bonus_freq = Counter(d["bonus"] for d in draws)
    expected = n * PICK / MAX_BALL
    chi2 = sum((freq[b] - expected) ** 2 / expected for b in range(1, MAX_BALL + 1))
    chi2_p = chi2_sf(chi2, MAX_BALL - 1)

    last_seen = {}
    for idx, d in enumerate(draws):
        for b in d["main"]:
            last_seen[b] = idx
    numbers = []
    for b in range(1, MAX_BALL + 1):
        idx = last_seen.get(b)
        numbers.append(
            {
                "number": b,
                "times_drawn": freq[b],
                "expected": round(expected, 2),
                "deviation_pct": round(100 * (freq[b] - expected) / expected, 2),
                "times_as_bonus": bonus_freq[b],
                "last_drawn_draw": draws[idx]["draw"] if idx is not None else "",
                "last_drawn_date": draws[idx]["date"].isoformat() if idx is not None else "",
                "draws_since": (n - 1 - idx) if idx is not None else n,
            }
        )

    consecutive = sum(any(b - a == 1 for a, b in zip(d["main"], d["main"][1:], strict=False)) for d in draws)
    p_consec = 1 - math.comb(MAX_BALL - PICK + 1, PICK) / COMBOS

    odd_split = Counter(sum(b % 2 for b in d["main"]) for d in draws)
    n_odd = (MAX_BALL + 1) // 2
    odd_expected = {
        k: n * math.comb(n_odd, k) * math.comb(MAX_BALL - n_odd, PICK - k) / COMBOS for k in range(PICK + 1)
    }

    even_n = draws_until_even_odds()
    latest = draws[-1]

    return {
        "raw_rows": raw_n,
        "draws": n,
        "removed": sorted(removed.values(), key=lambda r: int(r["draw_number"])),
        "first": draws[0],
        "latest": latest,
        "years": round((latest["date"] - draws[0]["date"]).days / 365.25, 1),
        "combos": COMBOS,
        "unique_combos": len(combos),
        "repeats": repeats,
        "pairs": pairs,
        "expected_repeats": pairs / COMBOS,
        "p_no_repeat": p_no_repeat(n),
        "even_odds_draws": even_n,
        "even_odds_eta_years": (even_n - n) / DRAWS_PER_YEAR,
        "overlap": overlap_table,
        "best5": best5,
        "numbers": numbers,
        "expected_freq": expected,
        "chi2": chi2,
        "chi2_p": chi2_p,
        "consecutive": consecutive,
        "p_consecutive": p_consec,
        "odd_split": odd_split,
        "odd_expected": odd_expected,
    }


# -------------------------------------------------------------- outputs ----


def write_clean_csv(draws_rows):
    draws = clean_draws(draws_rows)
    with CLEAN_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["draw_number", "date", "weekday", "n1", "n2", "n3", "n4", "n5", "n6", "bonus"])
        for d in draws:
            w.writerow([d["draw"], d["date"].isoformat(), d["date"].strftime("%a"), *d["main"], d["bonus"]])


def write_freq_csv(s):
    FREQ_CSV.parent.mkdir(exist_ok=True)
    with FREQ_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(s["numbers"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(s["numbers"])


def write_summary_json(s):
    SUMMARY_JSON.parent.mkdir(exist_ok=True)
    latest = s["latest"]
    data = {
        "latest_draw": {
            "draw_number": latest["draw"],
            "date": latest["date"].isoformat(),
            "numbers": latest["main"],
            "bonus": latest["bonus"],
        },
        "first_draw_date": s["first"]["date"].isoformat(),
        "draws": s["draws"],
        "removed_source_duplicates": [
            {"draw_number": int(r["draw_number"]), "copy_of": int(r["copy_of"]), "date": r["date"]}
            for r in s["removed"]
        ],
        "possible_combinations": s["combos"],
        "repeated_combinations": len(s["repeats"]),
        "expected_repeated_pairs": round(s["expected_repeats"], 4),
        "probability_of_no_repeat_so_far": round(s["p_no_repeat"], 4),
        "draws_until_50pct_chance_of_a_repeat": s["even_odds_draws"],
        "chi_square": round(s["chi2"], 3),
        "chi_square_df": MAX_BALL - 1,
        "chi_square_p_value": round(s["chi2_p"], 4),
    }
    SUMMARY_JSON.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def write_chart(s):
    CHART_SVG.parent.mkdir(exist_ok=True)
    nums = s["numbers"]
    exp = s["expected_freq"]
    W, H = 900, 320
    left, right, top, bottom = 44, 16, 40, 40
    pw, ph = W - left - right, H - top - bottom
    vals = [x["times_drawn"] for x in nums]
    lo = 0  # zero baseline: truncated bars would exaggerate normal variation
    hi = math.ceil(max(vals + [exp]) * 1.08 / 50) * 50
    y = lambda v: top + ph - (v - lo) / (hi - lo) * ph
    slot = pw / len(nums)
    bw = slot * 0.72
    hot = {x["number"] for x in sorted(nums, key=lambda x: -x["times_drawn"])[:5]}
    cold = {x["number"] for x in sorted(nums, key=lambda x: x["times_drawn"])[:5]}

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
        "<style>.t{fill:#8b949e;font-size:11px}.h{fill:#8b949e;font-size:13px;font-weight:600}"
        ".g{stroke:#8b949e;stroke-opacity:.18}</style>",
        f'<text class="h" x="{left}" y="22">How often each number has been drawn '
        f"({s['draws']:,} draws, {s['first']['date'].year}–{s['latest']['date'].year})</text>",
    ]
    step = 50 if hi <= 400 else 100
    for v in range(lo, hi + 1, step):
        parts.append(f'<line class="g" x1="{left}" x2="{W - right}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        parts.append(f'<text class="t" x="{left - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for i, x in enumerate(nums):
        cx = left + i * slot + (slot - bw) / 2
        color = "#f97316" if x["number"] in hot else "#38bdf8" if x["number"] in cold else "#6366f1"
        yy = y(x["times_drawn"])
        parts.append(
            f'<rect x="{cx:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{top + ph - yy:.1f}" rx="2" fill="{color}">'
            f"<title>{x['number']}: drawn {x['times_drawn']} times</title></rect>"
        )
        parts.append(
            f'<text class="t" x="{cx + bw / 2:.1f}" y="{H - bottom + 15}" text-anchor="middle">{x["number"]}</text>'
        )
    ey = y(exp)
    parts.append(
        f'<line x1="{left}" x2="{W - right}" y1="{ey:.1f}" y2="{ey:.1f}" stroke="#eab308" '
        'stroke-width="1.5" stroke-dasharray="5 4"/>'
    )
    parts.append(
        f'<text class="t" x="{W - right}" y="{ey - 6:.1f}" text-anchor="end">expected if fair: {exp:.0f}</text>'
    )
    lx = left
    for color, label in (("#f97316", "5 most drawn"), ("#38bdf8", "5 least drawn"), ("#6366f1", "others")):
        parts.append(f'<rect x="{lx}" y="{H - 14}" width="10" height="10" rx="2" fill="{color}"/>')
        parts.append(f'<text class="t" x="{lx + 14}" y="{H - 5}">{label}</text>')
        lx += 120
    parts.append("</svg>")
    CHART_SVG.write_text("\n".join(parts) + "\n", encoding="utf-8")


def fmt_balls(main, bonus=None):
    s = " ".join(f"`{b:02d}`" for b in main)
    return s + (f" + bonus `{bonus:02d}`" if bonus is not None else "")


def one_in(p):
    return f"1 in {round(1 / p):,}"


def readme_header(s):
    latest = s["latest"]

    def badge(label, msg, color):
        esc = lambda x: quote(x.replace("-", "--").replace("_", "__").replace(" ", "_"), safe="")
        return f"https://img.shields.io/badge/{esc(label)}-{esc(msg)}-{color}"

    latest_label = "#{} · {}".format(latest["draw"], latest["date"].strftime("%d %b %Y"))
    return "\n".join(
        [
            f"[![Update draws](https://github.com/{REPO}/actions/workflows/update.yml/badge.svg)]"
            f"(https://github.com/{REPO}/actions/workflows/update.yml)",
            f"[![CI](https://github.com/{REPO}/actions/workflows/ci.yml/badge.svg)]"
            f"(https://github.com/{REPO}/actions/workflows/ci.yml)",
            "![Draws](" + badge("draws", format(s["draws"], ","), "6366f1") + ")",
            "![Latest draw](" + badge("latest draw", latest_label, "f97316") + ")",
            "![Repeated combinations](" + badge("repeated combinations", str(len(s["repeats"])), "22c55e") + ")",
            "",
            f"**Latest draw — #{latest['draw']} ({latest['date'].strftime('%A %d %B %Y')}):** "
            f"{fmt_balls(latest['main'], latest['bonus'])}",
        ]
    )


def readme_stats(s):
    n = s["draws"]
    nums = s["numbers"]
    by_freq = sorted(nums, key=lambda x: -x["times_drawn"])
    overdue = sorted(nums, key=lambda x: -x["draws_since"])[:5]
    L = []
    w = L.append

    w(
        "### 🎲 Not one combination has repeated — and here's why that's normal"
        if not s["repeats"]
        else f"### 🎲 {len(s['repeats'])} combination(s) have now been drawn twice"
    )
    w("")
    w(
        f"A 6/42 draw can produce **{s['combos']:,}** different combinations. "
        f"Over **{n:,} real draws** ({s['years']} years) "
        + (
            "no 6-number combination has ever been drawn twice."
            if not s["repeats"]
            else "these combinations have come up more than once: "
            + ", ".join(fmt_balls(list(c)) for c in s["repeats"])
            + "."
        )
    )
    w("")
    w(
        "That sounds astonishing, but it's the **birthday paradox** in reverse. "
        f"{n:,} draws make {s['pairs']:,} pairs of draws, and each pair matches with probability "
        f"1 in {s['combos']:,}. That gives:"
    )
    w("")
    w("| | |")
    w("| --- | --- |")
    w(f"| Expected number of repeated pairs so far | **{s['expected_repeats']:.2f}** |")
    w(f"| Probability of *zero* repeats after {n:,} draws | **{s['p_no_repeat']:.0%}** |")
    w(
        f"| Draws needed for a 50% chance of a first repeat | **{s['even_odds_draws']:,}** "
        f"(about {max(s['even_odds_eta_years'], 0):.1f} more years) |"
    )
    w("")
    w(
        "So a clean record is roughly a coin flip at this point. It fits a random draw, but "
        "it isn't proof on its own. The tests below are stronger evidence."
    )
    w("")

    w("### 🔍 How close have two draws come?")
    w("")
    w(
        "Every pair of draws compared, counting how many of the 6 main numbers they share. "
        "If the draw is random, the observed counts should track the expected ones, and they do:"
    )
    w("")
    w("| Numbers shared | Observed pairs | Expected if random |")
    w("| :---: | ---: | ---: |")
    for row in s["overlap"]:
        w(f"| {row['shared']} | {row['observed']:,} | {row['expected']:,.1f} |")
    w("")
    if s["best5"]:
        a, b = s["best5"][0]
        w(
            f"Example near-miss: draw #{a['draw']} ({a['date']:%d/%m/%Y}) {fmt_balls(a['main'])} "
            f"and draw #{b['draw']} ({b['date']:%d/%m/%Y}) {fmt_balls(b['main'])}, five numbers in common."
        )
        w("")

    w("### 📊 Is every number equally likely?")
    w("")
    w("![Frequency of each number](assets/frequency.svg)")
    w("")
    w(
        f"Each number should appear about **{s['expected_freq']:.0f}** times. A chi-square test on "
        f"the {MAX_BALL} counts gives χ² = {s['chi2']:.1f} with {MAX_BALL - 1} degrees of freedom, "
        f"**p = {s['chi2_p']:.2f}**. "
        + (
            'That\'s well within normal variation: the gaps between "hot" and "cold" numbers '
            "are what chance alone produces."
            if s["chi2_p"] > 0.05
            else "That is a larger spread than chance usually produces, worth a closer look."
        )
    )
    w("")
    w("| | Numbers |")
    w("| --- | --- |")
    w("| 🔥 Most drawn | " + ", ".join(f"**{x['number']}** ({x['times_drawn']})" for x in by_freq[:5]) + " |")
    w("| 🧊 Least drawn | " + ", ".join(f"**{x['number']}** ({x['times_drawn']})" for x in by_freq[-5:][::-1]) + " |")
    w("| ⏳ Longest absent | " + ", ".join(f"**{x['number']}** ({x['draws_since']} draws)" for x in overdue) + " |")
    w("")
    w(
        '> Hot, cold and "overdue" numbers make fun trivia, but they predict nothing. '
        "The balls have no memory, and every combination has the same odds every draw."
    )
    w("")

    w("### 🧠 Myth-busters")
    w("")
    w(
        f'- **"Consecutive numbers never come up."** {s["consecutive"] / n:.0%} of draws contained at '
        f"least one consecutive pair (like 14-15). The maths predicts {s['p_consecutive']:.0%}."
    )
    common = max(s["odd_split"], key=s["odd_split"].get)
    w(
        f'- **"Balanced odd/even picks are luckier."** The most common split was {common} odd / '
        f"{PICK - common} even ({s['odd_split'][common] / n:.0%} of draws, expected "
        f"{s['odd_expected'][common] / n:.0%}). Balanced splits show up more often because there "
        "are more ways to make them. Any single balanced ticket is no more likely to win."
    )
    w(
        f'- **"`1 2 3 4 5 6` can\'t win."** It has exactly the same odds as any other ticket: '
        f"1 in {s['combos']:,}. It's just a popular pick, so a win would be split many ways."
    )
    w("")

    w("### 🎯 Odds for a single ticket")
    w("")
    w("| Match | Probability | Odds |")
    w("| --- | ---: | ---: |")
    p6 = 1 / COMBOS
    p5b = math.comb(6, 5) * 1 / COMBOS
    p5 = math.comb(6, 5) * (MAX_BALL - PICK - 1) / COMBOS
    p4 = math.comb(6, 4) * math.comb(MAX_BALL - PICK, 2) / COMBOS
    p3 = math.comb(6, 3) * math.comb(MAX_BALL - PICK, 3) / COMBOS
    for label, p in (("6 numbers (jackpot)", p6), ("5 + bonus", p5b), ("5", p5), ("4", p4), ("3", p3)):
        w(f"| {label} | {p:.7%} | {one_in(p)} |")
    w("")
    w(
        f"Playing one ticket every Monday and Thursday, you'd wait on average "
        f"**{COMBOS / DRAWS_PER_YEAR:,.0f} years** for a jackpot."
    )
    return "\n".join(L)


def replace_block(text, name, body):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    i, j = text.find(start), text.find(end)
    if i == -1 or j == -1:
        raise ValueError(f"README is missing the {name} markers")
    return text[: i + len(start)] + "\n" + body.strip() + "\n" + text[j:]


def update_readme(s):
    text = README.read_text(encoding="utf-8")
    text = replace_block(text, "HEADER", readme_header(s))
    text = replace_block(text, "STATS", readme_stats(s))
    README.write_text(text, encoding="utf-8")


def build_all():
    rows = load_rows()
    s = compute(rows)
    write_clean_csv(rows)
    write_freq_csv(s)
    write_summary_json(s)
    write_chart(s)
    update_readme(s)
    return s


if __name__ == "__main__":
    s = build_all()
    print(f"{s['draws']} draws, latest #{s['latest']['draw']} on {s['latest']['date']}")
