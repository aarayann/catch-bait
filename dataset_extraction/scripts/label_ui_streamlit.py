from __future__ import annotations

import argparse
from pathlib import Path

import streamlit as st

from _bootstrap import ROOT
from clickbait_pipeline.env import data_dir, stages_dir
from clickbait_pipeline.jsonl import append_jsonl, read_jsonl
from clickbait_pipeline.schema import normalize_record


def parse_script_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--input", type=Path, default=stages_dir() / "04_auto_labeled.jsonl")
    parser.add_argument("--labels", type=Path, default=data_dir() / "manual_labels.jsonl")
    parser.add_argument("--thumbnail-root", type=Path, default=data_dir())
    args, _ = parser.parse_known_args()
    return args


def latest_manual_labels(path: Path) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for row in read_jsonl(path):
        latest[row.get("video_id", "")] = row
    return latest


def load_rows(input_path: Path) -> list[dict]:
    return [normalize_record(row) for row in read_jsonl(input_path)]


def pick_review_rows(rows: list[dict], manual_map: dict[str, dict]) -> list[dict]:
    pending: list[dict] = []
    for row in rows:
        if row["auto_label"] != -1 and row["label_status"] != "manual_reviewed":
            continue
        manual = manual_map.get(row["video_id"])
        if manual:
            row["label"] = manual.get("label")
            row["notes"] = manual.get("notes", "")
            row["label_status"] = manual.get("label_status", "manual_reviewed")
            row["label_confidence"] = manual.get("label_confidence", 1.0)
        pending.append(row)
    return pending


def save_label(labels_path: Path, row: dict, label: int, notes: str) -> None:
    append_jsonl(
        labels_path,
        {
            "video_id": row["video_id"],
            "label": label,
            "label_status": "manual_reviewed",
            "label_confidence": 1.0,
            "notes": notes.strip(),
        },
    )


def main() -> None:
    args = parse_script_args()
    st.set_page_config(page_title="Clickbait Labeling UI", layout="wide")
    st.title("Clickbait Dataset Labeling")

    rows = load_rows(args.input)
    manual_map = latest_manual_labels(args.labels)
    review_rows = pick_review_rows(rows, manual_map)

    if not review_rows:
        st.success("No rows need manual review.")
        return

    if "row_index" not in st.session_state:
        st.session_state.row_index = 0

    row = review_rows[st.session_state.row_index]
    st.caption(f"Review item {st.session_state.row_index + 1} / {len(review_rows)}")

    left, right = st.columns([1, 1.35])
    with left:
        thumbnail_path = args.thumbnail_root / row["thumbnail_path"] if row["thumbnail_path"] else None
        if thumbnail_path and thumbnail_path.exists():
            st.image(str(thumbnail_path), use_container_width=True)
        else:
            st.info("Thumbnail not found on disk.")
    with right:
        st.subheader(row["title"] or "(untitled)")
        st.write(f"Channel: `{row['channel_title']}`")
        st.write(f"Category: `{row['channel_category']}`")
        st.write(f"Current heuristic score: `{row['heuristic_score']}`")
        st.write(f"Current reasons: `{', '.join(row['heuristic_reasons']) or 'None'}`")
        st.text_area("Description", value=row["description"], height=180, disabled=True)
        transcript_preview = row["transcript"][:6000] if row["transcript"] else ""
        st.text_area("Transcript", value=transcript_preview, height=260, disabled=True)

    default_note = row.get("notes", "")
    notes = st.text_area("Notes", value=default_note, height=90)

    nav_left, nav_mid, nav_right = st.columns(3)
    with nav_left:
        if st.button("Mark Not Clickbait", use_container_width=True):
            save_label(args.labels, row, 0, notes)
            st.session_state.row_index = min(st.session_state.row_index + 1, len(review_rows) - 1)
            st.rerun()
    with nav_mid:
        if st.button("Mark Clickbait", use_container_width=True):
            note_text = notes or "User manually confirmed as clickbait after review."
            save_label(args.labels, row, 1, note_text)
            st.session_state.row_index = min(st.session_state.row_index + 1, len(review_rows) - 1)
            st.rerun()
    with nav_right:
        prev_disabled = st.session_state.row_index == 0
        next_disabled = st.session_state.row_index >= len(review_rows) - 1
        prev_col, next_col = st.columns(2)
        with prev_col:
            if st.button("Prev", use_container_width=True, disabled=prev_disabled):
                st.session_state.row_index -= 1
                st.rerun()
        with next_col:
            if st.button("Next", use_container_width=True, disabled=next_disabled):
                st.session_state.row_index += 1
                st.rerun()


if __name__ == "__main__":
    main()
