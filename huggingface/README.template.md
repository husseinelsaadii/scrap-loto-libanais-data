---
pretty_name: Loto Libanais - Lebanese Lottery Draws (6/42)
license: other
license_name: no-license-granted
license_link: https://www.lldj.com/en/TermsOfUse
language:
  - en
size_categories:
  - 1K<n<10K
task_categories:
  - tabular-classification
  - time-series-forecasting
tags:
  - lottery
  - loto
  - loto-libanais
  - lebanese-loto
  - lebanese-lottery
  - lebanon
  - lotto
  - probability
  - statistics
  - randomness
  - tabular
configs:
  - config_name: draws
    default: true
    data_files: draws.csv
  - config_name: number_frequency
    data_files: number_frequency.csv
---

# 🇱🇧 Loto Libanais: Lebanese Lottery Draws (6/42), 2002 to today

Every Lebanese Loto result since the first draw on {first_date}, in one clean table.
Also searched for as *Lebanese Loto*, *Lebanon lottery results*, *Loto Liban* and *اللوتو اللبناني*.

| Draws | Latest draw | Numbers | Bonus |
|---|---|---|---|
| **{draws}** | #{latest_no}, {latest_date} | {latest_numbers} | {bonus} |

> **Unofficial.** Not affiliated with or endorsed by La Libanaise des Jeux (LLDJ).
> Always check results on [lldj.com](https://www.lldj.com).

## Load it

```python
from datasets import load_dataset

draws = load_dataset("husseinelsaadi/loto-libanais-lebanese-lottery-draws", "draws", split="train")
print(draws[-1])
```

With pandas:

```python
import pandas as pd

df = pd.read_csv("hf://datasets/husseinelsaadi/loto-libanais-lebanese-lottery-draws/draws.csv", parse_dates=["date"])
```

## What's inside

**`draws`**: one row per draw

| Column | Meaning |
|---|---|
| `draw_number` | Official draw number |
| `date` | Draw date, `YYYY-MM-DD` |
| `weekday` | Day of the week |
| `n1` to `n6` | The six main numbers, sorted from low to high (not the order they were drawn) |
| `bonus` | The bonus ball |

**`number_frequency`**: one row per number from 1 to 42, with how often it was drawn, how often
you would expect it, times as bonus, and when it last appeared.

## Good uses

- Teaching probability: the birthday paradox, chi-square tests, expected versus observed counts
- Practising pandas, SQL and charts on a small, clean, real table
- Showing why "hot" and "overdue" numbers don't help

**It cannot predict a draw.** Every combination has the same odds every time: 1 in {combos}.

## How it was made

A Python scraper collects each result, then checks run before anything is saved. The source site had
{dupes} duplicated entries, which are removed, and some mistyped dates, which are corrected. Every change is
listed in the [GitHub repository](https://github.com/husseinelsaadii/scrap-loto-libanais-data), along
with the code and tests.

Draws take place on Monday and Thursday. {update_note}

## Source and rights

The results are published by [La Libanaise des Jeux](https://www.lldj.com). I don't own them and I
can't license them to you. LLDJ's [Terms of Use](https://www.lldj.com/en/TermsOfUse) restrict copying
and republishing content from its site, so check them before reusing this data, and don't use it
commercially without LLDJ's permission. If you represent LLDJ and want something changed or removed,
please open a discussion on this page.

Play responsibly. In Lebanon, lottery play is for adults aged 18 and over.

Made by [Hussein El Saadi](https://huggingface.co/husseinelsaadi).
