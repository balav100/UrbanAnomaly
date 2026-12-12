# Methodology

1. Validate UTF-8 CSVs, numeric ranges and stable geographic coordinates. Convert timestamps with explicit offsets to UTC and round down to an hour. Join matching station-hour keys. Coincident values must agree.
2. Split at the 70th percentile of unique observed hours. Require 24 baseline values to model a metric and 12 baseline rows at a station. Use a pooled median when a supported station has fewer than 12 observations for one metric.
3. Center the measurements on earlier station medians. Divide residuals by the earlier pooled median absolute residual with scale factor 1.4826. For zero scale, fall back to earlier standard deviation and then a unit scale.
4. Require at least half of the modeled metric values, rounded up, at each scored row. Fill remaining residuals with zero and clip at ±50 for the model. Fit 96 isolation trees on the earlier data with seed 42. Use the earlier empirical score quantile as the threshold.
5. Cluster later flagged signatures via seeded K-means, with up to three profiles. The evidence table contains up to 250 high-scoring rows. The map and timeline count the full alert set.
6. Compute pairwise Spearman correlations on station-centered later values where at least 20 paired observations exist. Evidence includes paired counts. Correlations describe associations and support follow-up.

The evaluation window may have legitimate shifts such as seasonality or changes in sensor placement. The model has no explicit hour-of-day or day-of-week correction. Mean or median offset checks cannot separate calibration drift from changes in environmental conditions. Zero imputation can obscure missingness patterns. K-means profiles are descriptive and may vary across uploads. Geographic sample points approximate named areas. OpenStreetMap tiles may be unavailable when the browser cannot reach the provider.
