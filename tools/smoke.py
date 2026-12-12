"""Verify the public or local service with a real sample request."""
import argparse
import json
import time
from urllib.parse import urlparse
from urllib.request import urlopen


def verify(base):
    if urlparse(base).scheme != "https" and urlparse(base).hostname not in {"localhost", "127.0.0.1"}:
        raise ValueError("Public smoke tests require HTTPS.")
    with urlopen(base + "/", timeout=60) as page:
        assert b"<title>UrbanAnomaly" in page.read()
    with urlopen(base + "/api/health", timeout=15) as health:
        assert json.load(health) == {"status": "ok"}
    started = time.perf_counter()
    with urlopen(base + "/api/sample", timeout=45) as sample:
        result = json.load(sample)
    assert result["quality"]["aligned_rows"] == 2688
    assert len(result["stations"]) == 8
    assert 0 < result["alert_count"] < result["scored_rows"]
    print(f"sample: {result['alert_count']} alerts from {result['scored_rows']} scored rows")
    print(f"sample request: {(time.perf_counter() - started) * 1000:.0f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    verify(parser.parse_args().url.rstrip("/"))
