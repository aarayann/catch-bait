from __future__ import annotations

import argparse
import csv
from pathlib import Path

from clickbait_pipeline.env import data_dir
from clickbait_pipeline.jsonl import read_jsonl
from clickbait_pipeline.schema import FIELD_ORDER, csv_ready_record, normalize_record


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export JSONL dataset to CSV.")
    parser.add_argument("--input", type=Path, default=data_dir() / "dataset_complete.jsonl")
    parser.add_argument("--output", type=Path, default=data_dir() / "dataset_complete.csv")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = [csv_ready_record(normalize_record(row)) for row in read_jsonl(args.input)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELD_ORDER)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Exported {len(rows)} rows -> {args.output}")


if __name__ == "__main__":
    main()
