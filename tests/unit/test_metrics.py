"""Unit tests for the Stage 2 metrics contract."""

from __future__ import annotations

from datetime import datetime
from inspect import signature

import pytest

from app.models.activity import Activity
from app.models.metrics import ActivitySummary, MetricsSnapshot
from app.services.metrics import MetricsError, compute_metrics


def test_metrics_snapshot_construction_uses_stage_2_contract() -> None:
    snapshot = MetricsSnapshot(
        total_activities=1,
        total_distance_km=10.5,
        total_duration_min=52.0,
        average_heart_rate=148.0,
        average_training_load=83.4,
        hr_sample_count=1,
        training_load_sample_count=1,
        days_since_last_activity=1,
        last_activity=ActivitySummary(
            date=datetime(2026, 3, 28, 7, 15, 0),
            distance_km=10.5,
            duration_min=52.0,
            avg_hr=148,
            training_load=83.4,
        ),
        seven_day_sessions=1,
        seven_day_distance_km=10.5,
        seven_day_duration_min=52.0,
        fourteen_day_sessions=1,
        fourteen_day_distance_km=10.5,
        fourteen_day_duration_min=52.0,
        longest_recent_rest_gap_days=1,
        recent_average_load=83.4,
        last_session_load_bucket="high",
        rolling_load_trend="flat",
    )

    assert snapshot.last_activity.avg_hr == 148
    assert snapshot.last_session_load_bucket == "high"
    assert snapshot.rolling_load_trend == "flat"


def test_compute_metrics_exposes_stage_2_service_contract() -> None:
    params = signature(compute_metrics).parameters

    assert list(params) == ["activities", "as_of"]
    assert params["activities"].kind.name == "POSITIONAL_OR_KEYWORD"
    assert params["as_of"].kind.name == "KEYWORD_ONLY"

    with pytest.raises(MetricsError, match=r"compute_metrics is not implemented yet\."):
        compute_metrics(
            [
                Activity(
                    date=datetime(2026, 3, 28, 7, 15, 0),
                    distance_km=10.5,
                    duration_min=52.0,
                    avg_hr=148,
                    training_load=83.4,
                )
            ],
            as_of=datetime(2026, 3, 29, 12, 0, 0),
        )
