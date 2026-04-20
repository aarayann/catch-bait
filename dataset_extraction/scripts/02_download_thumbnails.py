from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import ROOT
from clickbait_pipeline.env import data_dir, stages_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record
from clickbait_pipeline.thumbs import download_thumbnail


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download thumbnails and fill thumbnail_path.")
    parser.add_argument("--input", type=Path, default=stages_dir() / "01_collected.jsonl")
    parser.add_argument("--output", type=Path, default=stages_dir() / "02_with_thumbnails.jsonl")
    parser.add_argument("--thumbnail-dir", type=Path, default=data_dir() / "thumbnails")
    parser.add_argument("--overwrite-files", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = [normalize_record(row) for row in read_jsonl(args.input)]
    for row in rows:
        if not row["video_id"] or not row["thumbnail_url"]:
            continue
        file_path = args.thumbnail_dir / f"{row['video_id']}.jpg"
        if args.overwrite_files or not file_path.exists():
            try:
                download_thumbnail(row["thumbnail_url"], file_path)
            except Exception:
                continue
        row["thumbnail_path"] = f"thumbnails/{row['video_id']}.jpg"
    write_jsonl(args.output, rows)
    print(f"Updated {len(rows)} rows -> {args.output}")


if __name__ == "__main__":
    main()
