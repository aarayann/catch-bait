from __future__ import annotations

import argparse
from pathlib import Path

from clickbait_pipeline.env import data_dir, stages_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Keep only rows with label + thumbnail + transcript.")
    parser.add_argument("--input", type=Path, default=stages_dir() / "05_merged_labels.jsonl")
    parser.add_argument("--output", type=Path, default=data_dir() / "dataset_complete.jsonl")
    parser.add_argument("--data-root", type=Path, default=data_dir())
    return parser.parse_args()


def has_local_thumbnail(row: dict, data_root: Path) -> bool:
    if not row["thumbnail_path"]:
        return False
    return (data_root / row["thumbnail_path"]).exists()


def is_complete(row: dict, data_root: Path) -> bool:
    return (
        row["label"] in (0, 1)
        and bool(row["transcript"].strip())
        and bool(row["thumbnail_path"].strip())
        and has_local_thumbnail(row, data_root)
    )


def main() -> None:
    args = parse_args()
    rows = [normalize_record(row) for row in read_jsonl(args.input)]
    complete_rows = [row for row in rows if is_complete(row, args.data_root)]
    write_jsonl(args.output, complete_rows)
    print(f"Kept {len(complete_rows)} complete rows -> {args.output}")


if __name__ == "__main__":
    main()
