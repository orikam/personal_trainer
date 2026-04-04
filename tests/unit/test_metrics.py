"""Unit tests for the Stage 2 metrics contract."""

from __future__ import annotations

from datetime import datetime, timezone
from inspect import signature

import pytest

from app.models.activity import Activity
from app.models.metrics import ActivitySummary, MetricsSnapshot
from app.services.metrics import MetricsError, compute_metrics


def make_activity(date: datetime) -> Activity:
    return Activity(
        date=date,
        distance_km=10.5,
        duration_min=52.0,
        avg_hr=148,
        training_load=83.4,
    )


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

    snapshot = compute_metrics(
        [make_activity(datetime(2026, 3, 28, 7, 15, 0))],
        as_of=datetime(2026, 3, 29, 12, 0, 0),
    )

    assert isinstance(snapshot, MetricsSnapshot)


@pytest.mark.parametrize(
    ("activities", "as_of", "message"),
    [
        (
            [],
            datetime(2026, 3, 29, 12, 0, 0),
            r"No activities provided\.",
        ),
        (
            [
                make_activity(datetime(2026, 3, 28, 7, 15, 0)),
                make_activity(datetime(2026, 3, 29, 8, 0, 0, tzinfo=timezone.utc)),
            ],
            datetime(2026, 3, 30, 12, 0, 0),
            r"Activity dates must all be naive or all timezone-aware\.",
        ),
        (
            [make_activity(datetime(2026, 3, 28, 7, 15, 0))],
            datetime(2026, 3, 29, 12, 0, 0, tzinfo=timezone.utc),
            r"as_of must be naive to match activity dates\.",
        ),
        (
            [make_activity(datetime(2026, 3, 28, 7, 15, 0, tzinfo=timezone.utc))],
            datetime(2026, 3, 29, 12, 0, 0),
            r"as_of must be timezone-aware to match activity dates\.",
        ),
        (
            [make_activity(datetime(2026, 3, 30, 7, 15, 0))],
            datetime(2026, 3, 29, 12, 0, 0),
            r"Activity date cannot be in the future relative to as_of\.",
        ),
    ],
)
def test_compute_metrics_rejects_invalid_inputs(
    activities: list[Activity], as_of: datetime, message: str
) -> None:
    with pytest.raises(MetricsError, match=message):
        compute_metrics(activities, as_of=as_of)


def test_compute_metrics_rejects_non_datetime_activity_date() -> None:
    invalid_activity = Activity(
        date="2026-03-28T07:15:00",  # type: ignore[arg-type]
        distance_km=10.5,
        duration_min=52.0,
        avg_hr=148,
        training_load=83.4,
    )

    with pytest.raises(MetricsError, match=r"Activity date must be a datetime\."):
        compute_metrics([invalid_activity], as_of=datetime(2026, 3, 29, 12, 0, 0))


def test_compute_metrics_sorts_unsorted_input_internally() -> None:
    snapshot = compute_metrics(
        [
            make_activity(datetime(2026, 3, 29, 8, 0, 0)),
            make_activity(datetime(2026, 3, 27, 6, 30, 0)),
            make_activity(datetime(2026, 3, 28, 7, 15, 0)),
        ],
        as_of=datetime(2026, 3, 30, 12, 0, 0),
    )

    assert snapshot.total_activities == 3
    assert snapshot.last_activity == ActivitySummary(
        date=datetime(2026, 3, 29, 8, 0, 0),
        distance_km=10.5,
        duration_min=52.0,
        avg_hr=148,
        training_load=83.4,
    )


def test_compute_metrics_accepts_single_valid_activity() -> None:
    snapshot = compute_metrics(
        [make_activity(datetime(2026, 3, 28, 7, 15, 0))],
        as_of=datetime(2026, 3, 29, 12, 0, 0),
    )

    assert snapshot == MetricsSnapshot(
        total_activities=1,
        total_distance_km=0.0,
        total_duration_min=0.0,
        average_heart_rate=None,
        average_training_load=None,
        hr_sample_count=0,
        training_load_sample_count=0,
        days_since_last_activity=0,
        last_activity=ActivitySummary(
            date=datetime(2026, 3, 28, 7, 15, 0),
            distance_km=10.5,
            duration_min=52.0,
            avg_hr=148,
            training_load=83.4,
        ),
        seven_day_sessions=0,
        seven_day_distance_km=0.0,
        seven_day_duration_min=0.0,
        fourteen_day_sessions=0,
        fourteen_day_distance_km=0.0,
        fourteen_day_duration_min=0.0,
        longest_recent_rest_gap_days=0,
        recent_average_load=None,
        last_session_load_bucket="unknown",
        rolling_load_trend="insufficient_data",
    )
