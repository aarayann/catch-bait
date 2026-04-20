from __future__ import annotations

import argparse
from pathlib import Path

from clickbait_pipeline.env import stages_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record
from clickbait_pipeline.transcripts import fetch_best_transcript


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch transcripts with language fallback.")
    parser.add_argument("--input", type=Path, default=stages_dir() / "02_with_thumbnails.jsonl")
    parser.add_argument("--output", type=Path, default=stages_dir() / "03_with_transcripts.jsonl")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = [normalize_record(row) for row in read_jsonl(args.input)]
    for row in rows:
        if row["transcript_checked"] and not args.force:
            continue
        if not row["video_id"]:
            continue
        transcript_payload = fetch_best_transcript(row["video_id"])
        row.update(transcript_payload)
    write_jsonl(args.output, rows)
    print(f"Updated {len(rows)} rows -> {args.output}")


if __name__ == "__main__":
    main()
