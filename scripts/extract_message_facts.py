"""Run grouped message fact extraction and print results for manual review."""

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_loader import load_messages
from src.extraction import extract_facts_from_messages


def main() -> int:
    messages = load_messages(ROOT / "dataset" / "messages.csv")
    facts = extract_facts_from_messages(messages)
    print(f"Extracted facts: {len(facts)}")
    for fact in facts:
        print(
            f"{fact.source_message_id}: {fact.target_type}={fact.target_id} "
            f"{fact.fact_type} value={fact.value} new_date={fact.new_date} confidence={fact.confidence}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
