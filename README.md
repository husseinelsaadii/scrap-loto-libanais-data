# 🇱🇧 Loto Libanais: every draw since 2002, updated automatically

Every Lebanese Loto (6/42) result since the first draw in **September 2002**, in clean CSV files
that refresh themselves after each **Monday and Thursday** draw. Clone it, `pd.read_csv` it, and
see what 20+ years of randomness looks like.

> Unofficial and not affiliated with La Libanaise des Jeux. Code is MIT; the draw data belongs to
> its source. See [License and legal](#license-and-legal) before reusing it.

<!-- HEADER:START -->
[![Update draws](https://github.com/husseinelsaadii/scrap-loto-libanais-data/actions/workflows/update.yml/badge.svg)](https://github.com/husseinelsaadii/scrap-loto-libanais-data/actions/workflows/update.yml)
[![CI](https://github.com/husseinelsaadii/scrap-loto-libanais-data/actions/workflows/ci.yml/badge.svg)](https://github.com/husseinelsaadii/scrap-loto-libanais-data/actions/workflows/ci.yml)
![Draws](https://img.shields.io/badge/draws-2%2C465-6366f1)
![Latest draw](https://img.shields.io/badge/latest_draw-%232476_%C2%B7_17_Dec_2026-f97316)
![Repeated combinations](https://img.shields.io/badge/repeated_combinations-0-22c55e)

**Latest draw — #2476 (Thursday 17 December 2026):** `09` `25` `36` `39` `41` `42` + bonus `08`
<!-- HEADER:END -->

## ⚡ Grab the data

No scraping and no setup needed. Use the files directly:

| File | What's in it |
| --- | --- |
| [`loto_results_clean.csv`](loto_results_clean.csv) | **Start here.** One row per real draw: ISO date, weekday, the 6 numbers sorted, bonus ball |
| [`loto_results.csv`](loto_results.csv) | Same draws in the source site's original ball order, with a link to each draw's page |
| [`stats/number_frequency.csv`](stats/number_frequency.csv) | Per number: times drawn, expected, deviation, times as bonus, last seen, draws since |
| [`stats/summary.json`](stats/summary.json) | Machine-readable headline stats and the latest draw |

```python
import pandas as pd

url = "https://raw.githubusercontent.com/husseinelsaadii/scrap-loto-libanais-data/main/loto_results_clean.csv"
df = pd.read_csv(url, parse_dates=["date"])
df.tail()
```

```bash
curl -sL https://raw.githubusercontent.com/husseinelsaadii/scrap-loto-libanais-data/main/stats/summary.json
```

`loto_results_clean.csv` looks like this:

```csv
draw_number,date,weekday,n1,n2,n3,n4,n5,n6,bonus
1,2002-09-12,Thu,7,8,11,20,25,32,30
```

## 📈 What 20 years of draws say about randomness

*Everything in this section is regenerated after every draw.*

<!-- STATS:START -->
### 🎲 Not one combination has repeated — and here's why that's normal

A 6/42 draw can produce **5,245,786** different combinations. Over **2,465 real draws** (24.3 years) no 6-number combination has ever been drawn twice.

That sounds astonishing, but it's the **birthday paradox** in reverse. 2,465 draws make 3,036,880 pairs of draws, and each pair matches with probability 1 in 5,245,786. That gives:

| | |
| --- | --- |
| Expected number of repeated pairs so far | **0.58** |
| Probability of *zero* repeats after 2,465 draws | **56%** |
| Draws needed for a 50% chance of a first repeat | **2,697** (about 2.2 more years) |

So a clean record is roughly a coin flip at this point. It fits a random draw, but it isn't proof on its own. The tests below are stronger evidence.

### 🔍 How close have two draws come?

Every pair of draws compared, counting how many of the 6 main numbers they share. If the draw is random, the observed counts should track the expected ones, and they do:

| Numbers shared | Observed pairs | Expected if random |
| :---: | ---: | ---: |
| 0 | 1,126,424 | 1,127,611.9 |
| 1 | 1,309,507 | 1,309,484.8 |
| 2 | 512,612 | 511,517.5 |
| 3 | 82,729 | 82,669.5 |
| 4 | 5,477 | 5,470.8 |
| 5 | 131 | 125.0 |
| 6 | 0 | 0.6 |

Example near-miss: draw #3 (26/09/2002) `04` `10` `18` `35` `36` `38` and draw #656 (12/03/2009) `04` `18` `24` `35` `36` `38`, five numbers in common.

### 📊 Is every number equally likely?

![Frequency of each number](assets/frequency.svg)

Each number should appear about **352** times. A chi-square test on the 42 counts gives χ² = 49.9 with 41 degrees of freedom, **p = 0.16**. That's well within normal variation: the gaps between "hot" and "cold" numbers are what chance alone produces.

| | Numbers |
| --- | --- |
| 🔥 Most drawn | **20** (397), **14** (396), **4** (385), **12** (384), **22** (384) |
| 🧊 Least drawn | **26** (310), **31** (325), **5** (325), **7** (329), **36** (330) |
| ⏳ Longest absent | **3** (20 draws), **17** (20 draws), **33** (20 draws), **18** (19 draws), **26** (17 draws) |

> Hot, cold and "overdue" numbers make fun trivia, but they predict nothing. The balls have no memory, and every combination has the same odds every draw.

### 🧠 Myth-busters

- **"Consecutive numbers never come up."** 56% of draws contained at least one consecutive pair (like 14-15). The maths predicts 56%.
- **"Balanced odd/even picks are luckier."** The most common split was 3 odd / 3 even (33% of draws, expected 34%). Balanced splits show up more often because there are more ways to make them. Any single balanced ticket is no more likely to win.
- **"`1 2 3 4 5 6` can't win."** It has exactly the same odds as any other ticket: 1 in 5,245,786. It's just a popular pick, so a win would be split many ways.

### 🎯 Odds for a single ticket

| Match | Probability | Odds |
| --- | ---: | ---: |
| 6 numbers (jackpot) | 0.0000191% | 1 in 5,245,786 |
| 5 + bonus | 0.0001144% | 1 in 874,298 |
| 5 | 0.0040032% | 1 in 24,980 |
| 4 | 0.1801446% | 1 in 555 |
| 3 | 2.7221850% | 1 in 37 |

Playing one ticket every Monday and Thursday, you'd wait on average **50,440 years** for a jackpot.
<!-- STATS:END -->

## 🤖 How it stays up to date

A [GitHub Actions workflow](.github/workflows/update.yml) runs after each draw (Monday and
Thursday nights, with a catch-up run the next morning):

1. `scraper.py` asks [lldj.com](https://www.lldj.com/en/LatestResults/Loto) for the latest draw
   number and fetches only the draws missing from the CSV. Gaps left by an earlier failed run are
   filled in too.
2. Each page is validated: the draw number must match, with 7 distinct balls between 1 and 42.
3. `stats.py` rebuilds the clean CSV, the stats files, the chart and the live sections of this
   README.
4. If anything changed, the bot commits it. If the site can't be reached, the run fails and shows
   up red in the Actions tab.

You can also run it by hand from **Actions → Update draws → Run workflow**.

## 🧹 A note on the source data

On lldj.com, a few draw numbers show a **copy of a neighbouring result**: the same date and
all 7 balls identical. Draws 380–388 repeat draw 379 (17/08/2006), 463 repeats 462 (07/05/2007),
and 570 repeats 569 (15/05/2008). They aren't real repeated draws.

These copies are removed before export, so every row in the CSVs is a real, distinct draw. The
removed draw numbers are listed in [`removed_duplicates.csv`](removed_duplicates.csv), along with
the draw each one copies. If the site ever publishes another copy, the updater removes it and adds
it to that file automatically.

The source also shows **wrong dates for 10 draws in 2005–2006**. Nine have day and month swapped
(draw 229 is listed as 02/07/2005, but it sits between the draws of 3 and 10 February, so it's
really 07/02/2005), and one has a mistyped month. They're fixed through
[`date_corrections.csv`](date_corrections.csv), which records the source date, the corrected date
and the reason. Every corrected date lands on a Monday or Thursday, like the draws around it.

## ✅ Quality checks

Every push and pull request runs [CI](.github/workflows/ci.yml):

- **Lint:** `ruff check` and `ruff format --check`.
- **Tests:** `pytest` on Python 3.10, 3.12 and 3.13. The scraper is tested against fixed pages,
  without network access: parsing, rejecting broken pages, duplicate removal, date corrections and
  incremental updates. The maths is tested against textbook values.
- **Data integrity:** [`validate.py`](validate.py) checks that draw numbers are unique with no
  gaps, that each draw has 7 distinct balls in 1–42, that dates move forward, that no row is a copy
  of another, and that the clean CSV and stats files match the raw data.
- **Generated files in sync:** the README stats, chart and exports must match what
  `python main.py --stats` produces.

The scheduled updater runs the same validation and tests **before** it commits, so bad data never
reaches `main`. Dependabot keeps the Actions and Python dependencies up to date.

## 🛠️ Run it yourself

```bash
pip install -r requirements.txt
python main.py            # fetch new draws and rebuild everything
python main.py --stats    # offline: rebuild stats and README from the CSV
python main.py --full     # re-scrape all draws from #1 (slow, ~2,500 requests)
```

Python 3.10+. The only runtime dependencies are `requests` and `beautifulsoup4`.

To work on the code, install the dev tools and run the same checks as CI:

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest
python validate.py
```

<a id="license-and-legal"></a>

## ⚖️ License and legal

**Code: [MIT](LICENSE).** The scraper, stats, validation, tests and workflows are free to use,
change and share.

**Data: no license is granted.** The draw results are published by
[La Libanaise des Jeux](https://www.lldj.com) (LLDJ). This repository doesn't own them and doesn't
license them to you. Its own [Terms of Use](https://www.lldj.com/en/TermsOfUse) restrict copying
and republishing content from lldj.com, including public or commercial use. If you reuse the data,
check those terms yourself, and don't use it commercially without LLDJ's permission. The files here
are shared in good faith, for personal, educational and research use, and with full attribution to
the source.

- **Not affiliated.** This is an independent, unofficial project. It isn't endorsed by, sponsored
  by or connected to LLDJ. "Loto Libanais", "La Libanaise des Jeux" and related names and logos
  belong to their owners and are used here only to identify the source of the data.
- **No warranty.** The data may contain errors (see the source-data notes above). Always check
  results against [lldj.com](https://www.lldj.com) before relying on them, and never use this
  repository to claim a prize.
- **Takedown.** If you represent LLDJ and want any of this content changed or removed, please
  [open an issue](https://github.com/husseinelsaadii/scrap-loto-libanais-data/issues) and it will
  be handled promptly.
- **Play responsibly.** Nothing here can predict a draw: every combination has the same odds every
  time. Lottery play is for adults (18+ in Lebanon), so play for fun and only with money you can
  afford to lose.

---

⭐ If this dataset saved you some scraping, a star helps other people find it.
