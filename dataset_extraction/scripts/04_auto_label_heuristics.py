from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

from clickbait_pipeline.env import stages_dir
from clickbait_pipeline.jsonl import read_jsonl, write_jsonl
from clickbait_pipeline.schema import normalize_record


PHRASE_BUCKETS = {
    "breaking": [r"\bbreaking\b"],
    "finally": [r"\bfinally\b"],
    "secret": [r"\bsecret\b", r"\brahasya\b", r"\braaz\b"],
    "truth": [r"\btruth\b", r"\bsach\b", r"\bsachchai\b"],
    "kya": [r"\bkya\b", r"क्या"],
    "kaun": [r"\bkaun\b", r"कौन"],
    "kya hua": [r"kya hua", r"क्या हुआ"],
    "आखिर": [r"आखिर"],
    "खुलासा": [r"खुलासा"],
    "बड़ा खुलासा": [r"बड़ा खुलासा"],
    "झटका": [r"झटका"],
    "बड़ा झटका": [r"बड़ा झटका"],
}

EXPLICIT_CURIOSITY_PATTERNS = [
    r"you won't believe",
    r"must watch",
    r"wait for it",
    r"that's why",
    r"this is why",
    r"why .*?",
    r"what happens next",
]

HINDI_CURIOSITY_PATTERNS = [
    r"आखिर",
    r"कौन",
    r"क्या",
    r"क्यों",
    r"खुलासा",
    r"रहस्य",
    r"राज",
    r"सच",
    r"झटका",
]

HIGH_RISK_CATEGORY_WEIGHTS = {
    "news": 0.7,
    "entertainment": 0.8,
    "self_help": 0.8,
    "finance": 0.8,
}

SAFER_CATEGORY_WEIGHTS = {
    "education": -0.3,
    "lifestyle": -0.2,
    "tech": -0.1,
    "vlog": 0.0,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply heuristic triage labels.")
    parser.add_argument("--input", type=Path, default=stages_dir() / "03_with_transcripts.jsonl")
    parser.add_argument("--output", type=Path, default=stages_dir() / "04_auto_labeled.jsonl")
    return parser.parse_args()


def count_emoji(text: str) -> int:
    return sum(1 for char in text if ord(char) > 10_000)


def caps_ratio(text: str) -> float:
    letters = [char for char in text if char.isalpha() and char.isascii()]
    if not letters:
        return 0.0
    caps = sum(1 for char in letters if char.isupper())
    return caps / len(letters)


def add_reason(reasons: list[str], reason: str) -> None:
    if reason not in reasons:
        reasons.append(reason)


def score_record(row: dict) -> tuple[float, list[str]]:
    title = row["title"]
    description = row["description"]
    category = row["channel_category"]
    score = 0.0
    reasons: list[str] = []

    title_lower = title.lower()
    title_len = len(title.strip())

    phrase_hits: list[str] = []
    for canonical, patterns in PHRASE_BUCKETS.items():
        for pattern in patterns:
            if re.search(pattern, title, flags=re.IGNORECASE):
                phrase_hits.append(canonical)
                break
    if phrase_hits:
        add_reason(reasons, f"title_phrases:{','.join(phrase_hits)}")
        score += 0.9 + max(0, len(phrase_hits) - 1) * 0.3

    if "?" in title or "?" in title_lower or "?" in title.translate(str.maketrans({"?": "?"})):
        add_reason(reasons, "title_has_question")
        score += 0.8
    if "!" in title:
        add_reason(reasons, "title_has_exclamation")
        score += 0.6

    if title_len >= 70:
        add_reason(reasons, "very_long_title")
        score += 0.6
    elif 0 < title_len <= 18:
        add_reason(reasons, "very_short_title")
        score += 0.4

    emoji_total = count_emoji(title)
    if emoji_total >= 2:
        add_reason(reasons, f"emoji_count:{emoji_total}")
        score += 0.4 * min(emoji_total, 3)

    cap_score = caps_ratio(title)
    if cap_score >= 0.45:
        add_reason(reasons, f"high_caps_ratio:{cap_score:.2f}")
        score += 0.8

    if any(re.search(pattern, title_lower, flags=re.IGNORECASE) for pattern in EXPLICIT_CURIOSITY_PATTERNS):
        add_reason(reasons, "explicit_curiosity_prompt")
        score += 1.1

    if any(re.search(pattern, title, flags=re.IGNORECASE) for pattern in HINDI_CURIOSITY_PATTERNS):
        add_reason(reasons, "hindi_curiosity_prompt")
        score += 1.2

    if re.search(r"(what|why|how|kya|kaun).{0,20}(happened|hua|hai|tha)", title, flags=re.IGNORECASE):
        add_reason(reasons, "curiosity_gap_pattern")
        score += 1.0

    if category in HIGH_RISK_CATEGORY_WEIGHTS:
        add_reason(reasons, f"high_risk_category:{category}")
        score += HIGH_RISK_CATEGORY_WEIGHTS[category]
    elif category in SAFER_CATEGORY_WEIGHTS:
        add_reason(reasons, f"safer_category:{category}")
        score += SAFER_CATEGORY_WEIGHTS[category]

    if category == "news" and any(hit in phrase_hits for hit in ("आखिर", "कौन", "खुलासा", "बड़ा खुलासा", "झटका", "बड़ा झटका")):
        add_reason(reasons, "suspicious_news_curiosity_gap")
        score += 1.1

    if category == "entertainment" and (emoji_total >= 2 or "?" in title or "!" in title):
        add_reason(reasons, "high_hype_entertainment_style")
        score += 0.8

    if len(description.strip()) >= 200 and category in {"education", "tech"}:
        add_reason(reasons, "description_indicates_substance")
        score -= 0.3

    if not row["transcript"].strip():
        add_reason(reasons, "missing_transcript")
        score += 0.2

    return max(0.0, round(score, 1)), reasons


def apply_triage(row: dict) -> dict:
    score, reasons = score_record(row)
    row["heuristic_score"] = score
    row["heuristic_reasons"] = reasons

    if score <= 1.4:
        row["auto_label"] = 0
        row["label"] = 0
        row["label_status"] = "heuristic_negative"
        row["label_confidence"] = 0.95
    elif score >= 3.6:
        row["auto_label"] = 1
        row["label"] = 1
        row["label_status"] = "heuristic_positive"
        row["label_confidence"] = 0.75
    else:
        row["auto_label"] = -1
        row["label"] = None
        row["label_status"] = "unlabeled"
        row["label_confidence"] = None
    return row


def main() -> None:
    args = parse_args()
    rows = [apply_triage(normalize_record(row)) for row in read_jsonl(args.input)]
    write_jsonl(args.output, rows)
    print(f"Auto-labeled {len(rows)} rows -> {args.output}")


if __name__ == "__main__":
    main()
