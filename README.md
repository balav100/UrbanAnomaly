---
title: UrbanAnomaly
emoji: "📍"
colorFrom: green
colorTo: red
sdk: docker
app_port: 7860
pinned: false
---

# UrbanAnomaly

<img src="assets/logo.svg" alt="UrbanAnomaly logo" width="64" />

UrbanAnomaly is a workspace for investigating unusual readings across city monitoring feeds. It turns independent CSVs into a station-hour panel so analysts can check coverage, locate unusual conditions and trace alerts back to observations.

## What it does

- Aligns pollution, weather, traffic and mobility feeds by station and UTC hour, checks schema and coverage, and rejects conflicting observations.
- Fits a station-centered Isolation Forest to an earlier period and uses a threshold calibrated on the baseline to flag later readings.
- Groups matching residual patterns, maps station alert counts and computes exploratory Spearman associations.
- Shows observed and baseline values, exports JSON and includes a licensed Beijing sample.

## Architecture and workflow

```mermaid
flowchart LR
    A[React workspace] -->|Same-origin HTTP| B[FastAPI]
    C[UCI sample] --> B
    B --> D[CSV validation and UTC alignment]
    D --> E[Earlier baseline fit]
    E --> F[Later scoring and clustering]
    F --> G[Map, evidence, associations and export]
```

```mermaid
flowchart TD
    A[Open sample or choose CSV feeds] --> B[Run with a sensitivity setting]
    B --> C{Valid hourly panel?}
    C -->|Yes| D[Inspect quality and locate flagged hours]
    C -->|No| E[Correct the reported input]
    D --> F[Export evidence for follow-up]
```

React, TypeScript, Vite and Leaflet make the map and evidence interactive. FastAPI serves the client and API from the same origin. Pandas aligns the feeds and scikit-learn performs CPU-only anomaly detection and clustering.

## Data

The sample comes from [Beijing Multi-Site Air Quality Data](https://doi.org/10.24432/C5RK5G), UCI Machine Learning Repository, distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It includes PM₂.₅, temperature, wind speed and rainfall for eight areas on November 1–14, 2016, local time. The pipeline selected a subset, converted timestamps to UTC, preserved missing measurements and assigned approximate area reference points for visualization. Run `python tools/fetch_sample.py` to recreate it. Traffic and mobility are supported upload metrics.

## Run locally

Requires Python 3.12 and Node.js 24, or Docker.

```sh
python -m venv .venv
python -m pip install -r requirements-dev.txt
npm --prefix web ci
npm --prefix web run build
python -m uvicorn urban.main:app --host 127.0.0.1 --port 3000
```

Activate the virtual environment after creating it. Use `source .venv/bin/activate` with Bash or `.venv\Scripts\Activate.ps1` with PowerShell. Open `http://127.0.0.1:3000`. For Vite development mode, run the backend on port 3010 and start `npm --prefix web run dev`.

```sh
docker build -t urbananomaly .
docker run --rm -p 127.0.0.1:7860:7860 urbananomaly
```

## API and public deployment

Open `/docs` for OpenAPI. Use `GET /api/health`, `GET /api/sample` and `GET /api/sample.csv`. The analysis endpoint accepts `POST /api/analyze` with `Content-Type: text/csv` and ISO timestamp, station and numeric measurement columns. The web client separates up to four CSV documents with the ASCII record separator (0x1E). Both analysis endpoints accept a sensitivity from 0.01 through 0.20.

Public URL pending setup and verification. See [deployment instructions](docs/DEPLOYMENT.md).

## Screenshots

![Running UrbanAnomaly workspace](docs/screenshots/workspace.png)

[Overview screenshot](docs/screenshots/overview.png) · [Mobile screenshot](docs/screenshots/mobile.png)

## Method and evaluation

The first 70% of available UTC hours define the earlier baseline. For each station, measurements are centered on baseline medians and scaled using baseline dispersion. The model, alert threshold and scales are fitted using earlier readings. Later alerts are clustered by residual pattern. The displayed leading deviations are measurements for review, rather than feature contributions to the forest.

The sample aligned 2,688 rows, fitted on 1,880 and flagged 54 of 808 later observations at the default threshold. The real sample lacks anomaly labels. A fixed synthetic stress test detected all 6 injected events and flagged 4 additional rows among 48 later rows.

- [Architecture](docs/ARCHITECTURE.md)
- [Methodology and limitations](docs/METHODOLOGY.md)
- [Evaluation and performance](docs/EVALUATION.md)
- [Originality audit and references](docs/ORIGINALITY_AUDIT.md)

## Security and future work

Uploads are held in memory and bounded by bytes, rows, station count and concurrency. Use `.env.example` for environment defaults. The app uses public map tiles and web fonts. The model is re-fitted per analysis, with no serialized model ingestion. Shared public hosting needs provider-level edge limits and appropriately configured trusted proxy headers.

Future work includes event-label evaluation, geographically aligned public transport feeds, time-of-day baselines and uncertainty analysis for serially dependent correlations.
