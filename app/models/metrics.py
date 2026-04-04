"""Metrics domain models for Stage 2."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal


LastSessionLoadBucket = Literal["unknown", "low", "moderate", "high"]
RollingLoadTrend = Literal["insufficient_data", "down", "flat", "up"]


@dataclass(frozen=True)
class ActivitySummary:
    """Stable summary of a single activity for Stage 2 outputs."""

    date: datetime
    distance_km: float
    duration_min: float
    avg_hr: int | None
    training_load: float | None


@dataclass(frozen=True)
class MetricsSnapshot:
    """Single typed output object for all Stage 2 metrics."""

    total_activities: int
    total_distance_km: float
    total_duration_min: float
    average_heart_rate: float | None
    average_training_load: float | None
    hr_sample_count: int
    training_load_sample_count: int
    days_since_last_activity: int
    last_activity: ActivitySummary
    seven_day_sessions: int
    seven_day_distance_km: float
    seven_day_duration_min: float
    fourteen_day_sessions: int
    fourteen_day_distance_km: float
    fourteen_day_duration_min: float
    longest_recent_rest_gap_days: int
    recent_average_load: float | None
    last_session_load_bucket: LastSessionLoadBucket
    rolling_load_trend: RollingLoadTrend


__all__ = [
    "ActivitySummary",
    "LastSessionLoadBucket",
    "MetricsSnapshot",
    "RollingLoadTrend",
]
