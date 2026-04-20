# Catch Bait: YouTube Clickbait Detection

Catch Bait is an end-to-end machine learning system designed to detect YouTube clickbait. The architecture is modularly separated into three operational pipelines: Data Engineering (`dataset_extraction`), Model Training (`training`), and Serving (`app`).

## System Architecture

The following diagram maps the flow of data through the system, illustrating how each directory interacts with the next.

```mermaid
flowchart TD
    %% Dataset Extraction Phase
    subgraph Data_Engineering [1. Dataset Extraction Pipeline]
        A[YouTube APIs] -->|Raw Metadata & Transcripts| B(Collection Scripts)
        B --> C{Auto-Heuristics}
        C -->|Manual Validation| D[Local Streamlit Labeling UI]
        D --> E[(Cleaned Dataset.csv)]
    end

    %% Training Phase
    subgraph Model_Training [2. Model Training Pipeline]
        E -->|Ingest Base Truth| F[Jupyter EDA & Feature Eng.]
        F -->|Train XGBoost| G((Frozen Model Weights))
        G -.->|Generate Metrics| H[Evaluation Plots]
    end

    %% Application Phase
    subgraph Production_Application [3. Inference Serving]
        G -->|Pickled Object .pkl| I(Streamlit Hosting Server)
        I -->|Real-time Inference| J[Client System]
    end
```

## Module Breakdown

### 1. `dataset_extraction/` (ETL)
The Data Engineering backbone for building the operational dataset.
- Connects directly with **YouTube APIs** to scrape channel statistics, video manifests, thumbnails, and transcripts.
- Processes raw text into standard objects and routes them through heuristic-based auto-labeling algorithms.
- Exposes a localized server (`label_ui_streamlit.py`) allowing manual curation of complex or ambiguous subsets.
- Outputs the formal structured dataset required by the data scientists.

### 2. `training/` (Machine Learning)
Responsible for algorithm optimization, model generation, and precision validation.
- Parses the structured data from the extraction flow.
- A central `click_bait.ipynb` notebook handles the entire statistical lifecycle: parsing, train-test splitting, feature engineering, and hyperparameter tuning.
- Compiles standard performance visualizers (`eda.png`, `eval_plots.png`) tracking True Positive Rates and precision/recall metrics.
- Emits the trained, serialized inference model ready for production.

### 3. `app/` (Deployment)
The production-facing container for hosting inference logic.
- Ingests the fixed schema (`feature_config.json`) alongside the trained ML model state.
- Boots an interactive graphical interface (`src/streamlit_app.py`) for live querying.
- Accepts raw payload requests (e.g. target YouTube links), automatically extracts runtime features in the background, and serves real-time probability endpoint responses.

## Installation & Execution

Each architectural tier maintains strict environment isolation. Navigate to the desired module to initialize dependencies:

```bash
# E.g., Initializing the application inference environment
cd app/
pip install -r requirements.txt
streamlit run src/streamlit_app.py
```
