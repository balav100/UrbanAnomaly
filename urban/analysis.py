"""Align urban feeds and score unusual observations against an earlier baseline."""

import csv
import io
from itertools import combinations
from math import isfinite

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest

METRICS = ("pm25", "temperature", "wind", "rain", "traffic", "mobility")
COORDS = ("latitude", "longitude")
MAX_ROWS = 25_000
KEY = ["station", "timestamp"]


def align(feeds: list[bytes]) -> tuple[pd.DataFrame, dict]:
    records = {}
    input_rows = 0
    for content in feeds:
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""))
        fields = reader.fieldnames or []
        metrics = [column for column in METRICS if column in fields]
        if len(fields) != len(set(fields)) or not set(KEY).issubset(fields) or not metrics:
            raise ValueError("Each CSV needs timestamp, station, and at least one supported metric.")
        if any(coordinate in fields for coordinate in COORDS) and not set(COORDS).issubset(fields):
            raise ValueError("Provide latitude and longitude together.")
        for line, row in enumerate(reader, 2):
            input_rows += 1
            if input_rows > MAX_ROWS:
                raise ValueError(f"Use at most {MAX_ROWS:,} input rows across all files.")
            if None in row or None in row.values():
                raise ValueError(f"Line {line} has an incorrect number of fields.")
            station = row["station"].strip()
            if not station or len(station) > 60:
                raise ValueError(f"Line {line} needs a station name of 1 to 60 characters.")
            try:
                timestamp = pd.Timestamp(row["timestamp"])
                if timestamp.tzinfo is None:
                    raise ValueError
                timestamp = timestamp.tz_convert("UTC").floor("h")
            except (ValueError, TypeError, OverflowError):
                raise ValueError(f"Line {line} needs a valid timestamp with timezone, such as 2025-01-01T00:00:00Z.") from None
            point = records.setdefault((station, timestamp), {})
            for column in (*metrics, *COORDS):
                cell = row.get(column, "").strip()
                if not cell:
                    continue
                try:
                    value = float(cell)
                except ValueError:
                    raise ValueError(f"Line {line} contains a nonnumeric {column} value.") from None
                limit = {"latitude": 90, "longitude": 180}.get(column, 1e9)
                if not isfinite(value) or abs(value) > limit:
                    raise ValueError(f"Line {line} contains an out-of-range {column} value.")
                if column in point and point[column] != value:
                    raise ValueError(f"Conflicting {column} values for {station} at {timestamp}. Aggregate to hourly values first.")
                point[column] = value
    if not records:
        raise ValueError("The supplied files contain no observations.")
    data = pd.DataFrame((dict(zip(KEY, key), **values) for key, values in records.items()))
    data = data.sort_values(["timestamp", "station"], ignore_index=True)
    if data["station"].nunique() > 100:
        raise ValueError("Use at most 100 monitoring locations per analysis.")
    present = [column for column in METRICS if column in data and data[column].notna().any()]
    return data, {
        "input_rows": input_rows,
        "aligned_rows": len(data),
        "merged_rows": input_rows - len(data),
        "coverage": {column: int(data[column].count()) for column in present},
    }


def analyze(feeds: list[bytes], sensitivity: float = 0.05) -> dict:
    data, quality = align(feeds)
    timestamps = data["timestamp"].unique()
    if len(timestamps) < 48:
        raise ValueError("Supply at least 48 distinct hours for an earlier baseline and a later evaluation window.")
    cutoff = timestamps[int(len(timestamps) * 0.7)]
    early = data["timestamp"] < cutoff
    training = data.loc[early]
    metrics = [column for column in quality["coverage"] if training[column].count() >= 24]
    known_stations = training["station"].value_counts().loc[lambda counts: counts >= 12].index
    if not metrics or not len(known_stations):
        raise ValueError("The baseline needs 24 readings of a metric and 12 hourly rows at a location.")
    eligible = data.loc[data["station"].isin(known_stations)].copy()
    baseline = eligible[eligible["timestamp"] < cutoff]
    metrics = [column for column in metrics if baseline[column].count() >= 24]
    if not metrics:
        raise ValueError("Eligible monitoring locations need at least 24 baseline readings of a metric.")
    global_center = baseline[metrics].median()
    group = baseline.groupby("station")[metrics]
    centers = group.median().where(group.count() >= 12).fillna(global_center)
    centered = eligible[metrics] - centers.loc[eligible["station"]].set_axis(eligible.index)
    early_residuals = centered.loc[baseline.index]
    scale = (early_residuals.abs().median() * 1.4826).replace(0, np.nan)
    scale = scale.fillna(early_residuals.std().replace(0, np.nan)).fillna(1)
    residuals = centered.div(scale)
    supported = residuals.notna().sum(axis=1) >= (len(metrics) + 1) // 2
    features = residuals.loc[supported].fillna(0).clip(-50, 50)
    train = features.loc[features.index.intersection(baseline.index)]
    later = features.drop(train.index)
    if len(train) < 24 or later.empty:
        raise ValueError("Too many observations are missing metrics to score the later window.")
    model = IsolationForest(n_estimators=96, max_samples=256 if len(train) >= 256 else len(train), random_state=42)
    model.fit(train)
    baseline_scores = -model.score_samples(train)
    threshold = float(np.quantile(baseline_scores, 1 - sensitivity))
    scores = pd.Series(-model.score_samples(later), index=later.index)
    alerts = scores[scores > threshold].sort_values(ascending=False)
    labels = pd.Series(index=alerts.index, dtype="object")
    if len(alerts):
        signatures = later.loc[alerts.index]
        k = min(3, len(signatures) // 4, len(np.unique(signatures.round(5), axis=0)))
        labels[:] = "Profile 1"
        if k > 1:
            categories = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(signatures)
            labels[:] = [f"Profile {category + 1}" for category in categories]

    station_rows = []
    for name, readings in data.groupby("station"):
        anomalies = alerts.index.intersection(readings.index)
        coords = {column: None for column in COORDS}
        if all(column in readings for column in COORDS):
            pairs = readings[list(COORDS)].dropna().drop_duplicates()
            if len(pairs) > 1:
                raise ValueError(f"{name} has multiple coordinate pairs. Use a stable location per station.")
            if len(pairs) == 1:
                coords = pairs.iloc[0].to_dict()
        station_rows.append({
            "name": name, **coords, "observations": len(readings),
            "alerts": len(anomalies), "scored": len(readings.index.intersection(scores.index)),
        })
    events = []
    for index, score in alerts.head(250).items():
        reading = eligible.loc[index]
        drivers = residuals.loc[index].dropna().abs().nlargest(3).index
        events.append({
            "station": reading["station"], "timestamp": reading["timestamp"].isoformat(),
            "score": round(score, 5), "profile": labels[index],
            "drivers": [
                {"metric": key, "value": float(reading[key]), "baseline": float(centers.loc[reading["station"], key]),
                 "deviation": round(float(residuals.loc[index, key]), 2)}
                for key in drivers
            ],
        })
    # Center within each location to avoid cross-location level differences.
    correlations = []
    evaluation = centered.loc[later.index]
    for left, right in combinations(metrics, 2):
        pair = evaluation[[left, right]].dropna()
        if len(pair) >= 20 and pair[left].nunique() > 1 and pair[right].nunique() > 1:
            correlations.append({
                "left": left, "right": right, "rho": round(float(pair[left].corr(pair[right], method="spearman")), 3),
                "n": len(pair),
            })
    return {
        "quality": quality,
        "baseline_end": pd.Timestamp(cutoff).isoformat(),
        "observed_from": data["timestamp"].iloc[0].isoformat(),
        "observed_to": data["timestamp"].iloc[-1].isoformat(),
        "baseline_rows": len(train),
        "scored_rows": len(later),
        "excluded_later": int((~early).sum()) - len(later),
        "threshold": round(threshold, 5),
        "alert_count": len(alerts),
        "stations": station_rows,
        "events": events,
        "correlations": sorted(correlations, key=lambda item: -abs(item["rho"])),
        "timeline": [
            {"timestamp": day.isoformat(), "scored": len(rows), "alerts": int((rows > threshold).sum())}
            for day, rows in scores.groupby(eligible.loc[scores.index, "timestamp"].dt.floor("D"))
        ],
    }
