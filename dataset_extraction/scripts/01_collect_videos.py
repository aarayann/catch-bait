from __future__ import annotations

import argparse
import csv
from pathlib import Path

from _bootstrap import ROOT
from clickbait_pipeline.env import get_env, stages_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record
from clickbait_pipeline.yt_api import build_service, fetch_video_metadata, get_uploads_playlist_id, iter_playlist_video_ids


def load_channels(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect YouTube metadata from the configured channel list.")
    parser.add_argument("--channels", type=Path, default=ROOT / "config" / "channels.csv")
    parser.add_argument("--output", type=Path, default=stages_dir() / "01_collected.jsonl")
    parser.add_argument("--per-channel", type=int, default=int(get_env("YOUTUBE_PER_CHANNEL", "70") or "70"))
    parser.add_argument("--max-channels", type=int, default=None)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    channels = load_channels(args.channels)
    if args.max_channels:
        channels = channels[: args.max_channels]

    existing_by_video = {}
    if args.output.exists() and not args.overwrite:
        for row in read_jsonl(args.output):
            existing_by_video[row.get("video_id", "")] = normalize_record(row)

    service = build_service(get_env("YOUTUBE_API_KEY", required=True) or "")
    collected_rows: list[dict] = list(existing_by_video.values()) if existing_by_video else []

    for channel in channels:
        playlist_id = get_uploads_playlist_id(service, channel["channel_id"])
        video_ids = list(iter_playlist_video_ids(service, playlist_id, limit=args.per_channel))
        metadata_rows = fetch_video_metadata(service, video_ids)
        for row in metadata_rows:
            base = existing_by_video.get(row["video_id"], {})
            merged = normalize_record(
                {
                    **base,
                    **row,
                    "channel_id": channel["channel_id"],
                    "channel_title": channel["channel_title"],
                    "channel_category": channel["channel_category"],
                    "collection_source": "youtube_api",
                }
            )
            existing_by_video[merged["video_id"]] = merged

    collected_rows = sorted(
        existing_by_video.values(),
        key=lambda item: (item.get("published_at", ""), item.get("video_id", "")),
        reverse=True,
    )
    write_jsonl(args.output, collected_rows)
    print(f"Collected {len(collected_rows)} rows -> {args.output}")


if __name__ == "__main__":
    main()
