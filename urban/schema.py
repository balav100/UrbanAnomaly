"""Public response contract for the analysis API."""

from pydantic import BaseModel


class Quality(BaseModel):
    input_rows: int
    aligned_rows: int
    merged_rows: int
    coverage: dict[str, int]


class Station(BaseModel):
    name: str
    latitude: float | None
    longitude: float | None
    observations: int
    alerts: int
    scored: int


class Driver(BaseModel):
    metric: str
    value: float
    baseline: float
    deviation: float


class Event(BaseModel):
    station: str
    timestamp: str
    score: float
    profile: str
    drivers: list[Driver]


class Correlation(BaseModel):
    left: str
    right: str
    rho: float
    n: int


class Day(BaseModel):
    timestamp: str
    scored: int
    alerts: int


class Analysis(BaseModel):
    quality: Quality
    baseline_end: str
    observed_from: str
    observed_to: str
    baseline_rows: int
    scored_rows: int
    excluded_later: int
    threshold: float
    alert_count: int
    stations: list[Station]
    events: list[Event]
    correlations: list[Correlation]
    timeline: list[Day]
