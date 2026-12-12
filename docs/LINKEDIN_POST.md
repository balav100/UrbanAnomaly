# UrbanAnomaly · Investigating unusual readings across city sensor feeds

I built UrbanAnomaly to help analysts follow a flag back to the station, hour and recorded measurements that make it worth investigating.

UrbanAnomaly aligns independent readings into a UTC station-hour panel and validates missingness and conflicting measurements. It fits an Isolation Forest on the earlier window, then scores the later observations. An interactive map and the evidence table make it possible to compare observed values with the earlier station medians.

On a licensed Beijing air-quality and weather sample, it aligned 2,688 rows and flagged 54 of 808 later observations. The dataset has no anomaly labels. A separate deterministic synthetic stress test detected six injected events and flagged four additional rows.

Tech stack includes React, TypeScript, Leaflet, FastAPI, Pandas and scikit-learn.

GitHub destination: https://github.com/balav100/UrbanAnomaly
Live application: pending verified public hosting.

#AppliedAI #UrbanAnalytics #AnomalyDetection #Python #FastAPI
