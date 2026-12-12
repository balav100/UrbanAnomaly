# Architecture

The deployment is a single non-root container. Vite produces static assets mounted by FastAPI. Leaflet loads OpenStreetMap tiles in the browser and renders clickable station counts. The analysis request runs in a worker thread so health checks can respond while the model fits. One in-process analysis runs at a time. The default rate limit is per IP and in memory.

```mermaid
sequenceDiagram
    actor Analyst
    participant Client as React and Leaflet
    participant API as FastAPI
    participant Analysis as Pandas and scikit-learn
    Analyst->>Client: Choose sample or CSV feeds
    Client->>API: Request analysis
    API->>API: Check content type, limits and concurrency
    API->>Analysis: Parse, align, fit and score
    Analysis-->>API: Evidence and coverage
    API-->>Client: JSON result
    Client-->>Analyst: Map, timeline, tables and export
```

User-provided station names are rendered as text. Neither uploaded CSVs nor fitted models persist between requests. Provider processes and the Cloud runtime have separate network and resource limits.
