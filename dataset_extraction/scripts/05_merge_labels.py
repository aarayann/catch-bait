from __future__ import annotations

import argparse
from pathlib import Path

from clickbait_pipeline.env import data_dir, stages_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge append-only manual labels into the staged dataset.")
    parser.add_argument("--input", type=Path, default=stages_dir() / "04_auto_labeled.jsonl")
    parser.add_argument("--labels", type=Path, default=data_dir() / "manual_labels.jsonl")
    parser.add_argument("--output", type=Path, default=stages_dir() / "05_merged_labels.jsonl")
    return parser.parse_args()


def latest_labels(path: Path) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for row in read_jsonl(path):
        latest[row.get("video_id", "")] = row
    return latest


def main() -> None:
    args = parse_args()
    manual_by_video = latest_labels(args.labels)
    rows = [normalize_record(row) for row in read_jsonl(args.input)]
    for row in rows:
        manual = manual_by_video.get(row["video_id"])
        if not manual:
            continue
        row["label"] = int(manual["label"])
        row["label_status"] = manual.get("label_status", "manual_reviewed")
        row["label_confidence"] = float(manual.get("label_confidence", 1.0))
        if manual.get("notes"):
            row["notes"] = manual["notes"]
    write_jsonl(args.output, rows)
    print(f"Merged {len(manual_by_video)} manual labels -> {args.output}")


if __name__ == "__main__":
    main()
