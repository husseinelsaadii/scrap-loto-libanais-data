"""Update the Loto Libanais dataset and regenerate stats + README.

    python main.py            # fetch new draws, rebuild everything
    python main.py --full     # re-scrape every draw from 1 (slow, ~15 min)
    python main.py --stats    # skip the network, only rebuild stats/README
"""

import argparse
import sys

import scraper
import stats


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true", help="re-scrape every draw instead of only missing ones")
    ap.add_argument("--stats", action="store_true", help="only rebuild stats and README from the existing CSV")
    args = ap.parse_args()

    failed = []
    if not args.stats:
        _, new, failed = scraper.update(full=args.full)
        print(f"Added {len(new)} draw(s).")

    s = stats.build_all()
    print(f"{s['draws']:,} real draws, latest #{s['latest']['draw']} on {s['latest']['date']}.")

    if failed:
        print(f"Could not fetch draw(s): {failed}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
