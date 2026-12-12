from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from urban.analysis import align, analyze
from urban.main import SAMPLE


def synthetic(injections=False):
    generator = np.random.default_rng(123)
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    events = set()
    lines = ["timestamp,station,pm25,temperature"]
    for hour in range(160):
        timestamp = (start + timedelta(hours=hour)).isoformat()
        pm25 = max(0, generator.normal(24, 2.5))
        temperature = generator.normal(17, 2)
        if injections and hour in {120, 127, 134, 141, 148, 155}:
            events.add(timestamp)
            pm25 += 80
            temperature -= 35
        lines.append(f"{timestamp},Alpha,{pm25:.3f},{temperature:.3f}")
    return "\n".join(lines).encode(), events


def test_aligns_independent_feeds_with_different_offsets():
    weather = b"timestamp,station,temperature\n2025-01-01T09:04:00+08:00,Alpha,12\n"
    traffic = b"timestamp,station,traffic\n2025-01-01T01:52:00Z,Alpha,60\n"
    data, quality = align([weather, traffic])
    assert quality["merged_rows"] == 1
    assert data.loc[0, "traffic"] == 60
    assert data.loc[0, "temperature"] == 12


@pytest.mark.parametrize("body", [
    b"",
    b"timestamp,station,wind\n2025-01-01,Alpha,10",
    b"timestamp,station,wind\n2025-01-01T00:00Z,Alpha,nan",
    b"timestamp,station,wind\n2025-01-01T00:00Z,Alpha,10\n2025-01-01T00:30Z,Alpha,12",
    b"timestamp,station,wind\n2025-01-01T00:00Z,Alpha,10,extra",
    b"timestamp,station,wind,latitude\n2025-01-01T00:00Z,Alpha,10,50",
])
def test_rejects_invalid_input(body):
    with pytest.raises(ValueError):
        align([body])


def test_later_values_do_not_move_threshold():
    clean, _ = synthetic()
    changed, _ = synthetic(injections=True)
    baseline = analyze([clean])
    experimental = analyze([changed])
    assert baseline["threshold"] == experimental["threshold"]
    assert baseline["baseline_end"] == experimental["baseline_end"]
    assert baseline["baseline_rows"] == 112


def test_detects_synthetic_injected_events():
    data, expected = synthetic(injections=True)
    result = analyze([data])
    actual = {event["timestamp"] for event in result["events"]}
    assert len(expected & actual) >= 5
    assert len(actual - expected) <= 10


def test_real_data_has_expected_shape_and_deterministic_output():
    data = SAMPLE.read_bytes()
    result = analyze([data])
    assert analyze([data]) == result
    assert result["quality"]["aligned_rows"] == 2688
    assert 0 < result["alert_count"] < result["scored_rows"]
    assert len(result["stations"]) == 8
    assert all(result["baseline_end"] <= item["timestamp"] for item in result["events"])


@pytest.mark.parametrize("missing", ["station", "timestamp", "pm25"])
def test_requires_keys_and_supported_metrics(missing):
    headers = [key for key in ("station", "timestamp", "pm25") if key != missing]
    with pytest.raises(ValueError, match="supported metric"):
        align([",".join(headers).encode()])
