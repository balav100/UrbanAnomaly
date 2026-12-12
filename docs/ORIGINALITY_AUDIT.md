# Originality audit

| Check | Finding |
| --- | --- |
| Specific problem | City agencies publish feeds with incompatible timestamp offsets and missingness. UrbanAnomaly makes the station-hour joins and coverage visible. |
| Comparable projects | [PyOD](https://github.com/yzhao062/pyod) provides outlier models and [GeoPandas](https://github.com/geopandas/geopandas) provides geospatial data structures. Both are general-purpose libraries. |
| Contribution | The workflow combines explicit feed alignment, chronological station-centered detection, alert signature grouping, a map and a reviewable evidence table. Isolation Forest, Spearman correlation and k-means are established algorithms. |
| Real computation | The sample workflow fits and scores uploaded or bundled sensor data on every analysis. |
| Visual identity | A grid-and-deviation logomark, high-contrast atlas colors, a mapped station view and a UTC evidence timeline. |
| Reproducibility | A UCI download script, a deterministic synthetic stress test and end-to-end browser checks accompany the real data workflow. |
| Limitations | The bundled data cover air pollution and weather. Traffic and mobility require user-supplied hourly feeds with matching station identifiers. |
