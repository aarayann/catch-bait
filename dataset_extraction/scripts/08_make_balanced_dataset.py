from __future__ import annotations

import argparse
import random
from pathlib import Path

from clickbait_pipeline.env import data_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Downsample the majority class to create a balanced dataset.")
    parser.add_argument("--input", type=Path, default=data_dir() / "dataset_complete.jsonl")
    parser.add_argument("--output", type=Path, default=data_dir() / "dataset_complete_balanced.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)
    rows = [normalize_record(row) for row in read_jsonl(args.input)]
    negatives = [row for row in rows if row["label"] == 0]
    positives = [row for row in rows if row["label"] == 1]
    keep_count = min(len(negatives), len(positives))
    random.shuffle(negatives)
    random.shuffle(positives)
    balanced = negatives[:keep_count] + positives[:keep_count]
    random.shuffle(balanced)
    write_jsonl(args.output, balanced)
    print(f"Balanced dataset size: {len(balanced)} -> {args.output}")


if __name__ == "__main__":
    main()
