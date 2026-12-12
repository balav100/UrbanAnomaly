# Evaluation

| Measure | Observed result |
| --- | ---: |
| Beijing sample input and aligned rows | 2,688 |
| Baseline rows | 1,880 |
| Later scored rows | 808 |
| Later excluded rows | 0 |
| Flags at default sensitivity | 54 |
| Synthetic later rows | 48 |
| Injected events detected | 6 / 6 |
| Additional synthetic flags | 4 |
| Synthetic precision / recall / F1 | 0.60 / 1.00 / 0.75 |
| Pytest | 17 passed |
| Headless Chromium | Desktop and 390 px mobile flows passed |

The fixed-seed synthetic test injects large, simultaneous deviations in two measurements after the baseline cutoff. It tests detection and temporal leakage. The UCI sample has no anomaly labels, so the alert count is descriptive.

Five CPU analyses of the sample in the Cloud runtime took 357–464 ms in-process. Median 369 ms. Peak RSS for that benchmark process was 156,996 KiB. One localhost HTTP smoke request took 775 ms. These measurements describe the sample on the test machine. Upload caps are 2 MB, 25,000 input rows and 100 stations. Public latency, concurrent throughput and cold-start times remain unverified.

Invocations:

```sh
python -m pytest -q
python tools/smoke.py http://127.0.0.1:3000
python tools/browser_smoke.py http://127.0.0.1:3000
```

Install Playwright and Chromium to run the browser command. The managed Chromium run used the test-only HTTPS override because its local trust store rejected the environment proxy certificate for map tiles.
