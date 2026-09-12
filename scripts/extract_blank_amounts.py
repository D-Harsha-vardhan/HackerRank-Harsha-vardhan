"""Manual diagnostic for every image associated with a blank event amount."""

import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.extraction import extract_amount_from_image


def main() -> int:
    with (ROOT / "dataset" / "financial_events.csv").open(encoding="utf-8", newline="") as handle:
        blank_event_ids = {row["event_id"] for row in csv.DictReader(handle) if not row["amount"]}
    with (ROOT / "dataset" / "images.csv").open(encoding="utf-8", newline="") as handle:
        image_rows = [row for row in csv.DictReader(handle) if row["related_event_id"] in blank_event_ids]

    failures = 0
    for row in image_rows:
        image_path = ROOT / "dataset" / "media" / "images" / f"{row['image_id']}.png"
        try:
            result = extract_amount_from_image(str(image_path))
            print(f"{row['related_event_id']} {row['image_id']}: value={result.value} method={result.method} confidence={result.confidence}")
        except Exception as error:
            failures += 1
            print(f"{row['related_event_id']} {row['image_id']}: BLOCKED {error}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
