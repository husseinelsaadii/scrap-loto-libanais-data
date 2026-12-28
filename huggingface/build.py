"""Build the Hugging Face dataset folder from the validated files in this repo."""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUTO = "This page updates automatically after each draw."


def build(out: Path, update_note: str = AUTO) -> None:
    out.mkdir(parents=True, exist_ok=True)
    s = json.loads((ROOT / "stats/summary.json").read_text())
    latest = s["latest_draw"]
    readme = (
        (ROOT / "huggingface/README.template.md")
        .read_text(encoding="utf-8")
        .format(
            first_date=s["first_draw_date"],
            draws=f"{s['draws']:,}",
            latest_no=latest["draw_number"],
            latest_date=latest["date"],
            latest_numbers=" ".join(str(n) for n in latest["numbers"]),
            bonus=latest["bonus"],
            combos=f"{s['possible_combinations']:,}",
            dupes=len(s["removed_source_duplicates"]),
            update_note=update_note,
        )
    )
    (out / "README.md").write_text(readme, encoding="utf-8")
    shutil.copy(ROOT / "loto_results_clean.csv", out / "draws.csv")
    shutil.copy(ROOT / "stats/number_frequency.csv", out / "number_frequency.csv")


if __name__ == "__main__":
    build(Path(sys.argv[1]), *sys.argv[2:3])
