from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

from clickbait_pipeline.env import data_dir, get_env, packages_dir
from clickbait_pipeline.jsonl import read_jsonl
from clickbait_pipeline.manifest import build_manifest, write_manifest
from clickbait_pipeline.summary import summarize_rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a self-contained package folder and zip.")
    parser.add_argument("--complete-jsonl", type=Path, default=data_dir() / "dataset_complete.jsonl")
    parser.add_argument("--complete-csv", type=Path, default=data_dir() / "dataset_complete.csv")
    parser.add_argument("--balanced-jsonl", type=Path, default=data_dir() / "dataset_complete_balanced.jsonl")
    parser.add_argument("--balanced-csv", type=Path, default=data_dir() / "dataset_complete_balanced.csv")
    parser.add_argument("--data-root", type=Path, default=data_dir())
    parser.add_argument("--packages-dir", type=Path, default=packages_dir())
    return parser.parse_args()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def copy_dataset_with_thumbnails(dataset_path: Path, package_dir: Path, data_root: Path) -> None:
    destination = package_dir / dataset_path.name
    shutil.copy2(dataset_path, destination)
    rows = read_jsonl(dataset_path)
    for row in rows:
        thumbnail_path = row.get("thumbnail_path", "")
        if not thumbnail_path:
            continue
        source = data_root / thumbnail_path
        target = package_dir / thumbnail_path
        if source.exists() and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def maybe_copy(path: Path, package_dir: Path) -> None:
    if path.exists():
        shutil.copy2(path, package_dir / path.name)


def main() -> None:
    args = parse_args()
    prefix = get_env("PACKAGE_PREFIX", "portable_dataset") or "portable_dataset"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_dir = args.packages_dir / f"{prefix}_{stamp}"
    package_dir.mkdir(parents=True, exist_ok=True)

    copy_dataset_with_thumbnails(args.complete_jsonl, package_dir, args.data_root)
    copy_dataset_with_thumbnails(args.balanced_jsonl, package_dir, args.data_root)
    maybe_copy(args.complete_csv, package_dir)
    maybe_copy(args.balanced_csv, package_dir)

    complete_summary = summarize_rows(read_jsonl(args.complete_jsonl))
    balanced_summary = summarize_rows(read_jsonl(args.balanced_jsonl))
    write_json(package_dir / "dataset_complete.summary.json", complete_summary)
    write_json(package_dir / "dataset_complete_balanced.summary.json", balanced_summary)

    manifest = build_manifest(package_dir)
    write_manifest(package_dir / "MANIFEST.json", manifest)

    archive = shutil.make_archive(str(package_dir), "zip", root_dir=package_dir)
    print(f"Package directory -> {package_dir}")
    print(f"Package archive   -> {archive}")


if __name__ == "__main__":
    main()
