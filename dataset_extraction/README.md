# Dataset Extraction Pipeline

This folder recreates the dataset-building pipeline for the custom Indian YouTube clickbait dataset in this repo.

## What is included

- environment scaffolding: `.env`, `.env.example`
- channel seed list: `config/channels.csv`
- core helpers: `clickbait_pipeline/`
- stage scripts: `scripts/`
- reconstructed manual labels file: `data/manual_labels.jsonl`

## Pipeline order

1. `01_collect_videos.py`
2. `02_download_thumbnails.py`
3. `03_fetch_transcripts.py`
4. `04_auto_label_heuristics.py`
5. `label_ui_streamlit.py`
6. `05_merge_labels.py`
7. `06_make_complete_dataset.py`
8. `07_export_csv.py`
9. `08_make_balanced_dataset.py`
10. `09_make_portable_package.py`

## Quick start

Install dependencies:

```powershell
pip install -r dataset_extraction/requirements.txt
```

Add your YouTube API key in `dataset_extraction/.env`.

Run the default build stages:

```powershell
python dataset_extraction/scripts/01_collect_videos.py
python dataset_extraction/scripts/02_download_thumbnails.py
python dataset_extraction/scripts/03_fetch_transcripts.py
python dataset_extraction/scripts/04_auto_label_heuristics.py
streamlit run dataset_extraction/scripts/label_ui_streamlit.py
python dataset_extraction/scripts/05_merge_labels.py
python dataset_extraction/scripts/06_make_complete_dataset.py
python dataset_extraction/scripts/07_export_csv.py
python dataset_extraction/scripts/08_make_balanced_dataset.py
python dataset_extraction/scripts/09_make_portable_package.py
```

## Default artifacts

- staged JSONL files: `data/stages/`
- thumbnails: `data/thumbnails/`
- manual labels: `data/manual_labels.jsonl`
- complete dataset: `data/dataset_complete.jsonl`
- balanced dataset: `data/dataset_complete_balanced.jsonl`
- packages: `packages/`

## Notes

- `thumbnail_path` is stored as a relative path like `thumbnails/<video_id>.jpg`.
- ambiguous examples stay `unlabeled` after heuristics and are meant for the Streamlit review app.
- the released labeling workflow is heuristic triage plus human manual review, not Gemini/LLM labeling.
- `data/manual_labels.jsonl` was reconstructed from the final released dataset provenance so the merge stage has the expected audit trail file.