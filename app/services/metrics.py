"""Stage 2 metrics service contract."""

from __future__ import annotations

from datetime import datetime

from app.models.activity import Activity
from app.models.metrics import ActivitySummary, MetricsSnapshot


class MetricsError(ValueError):
    """Raised when Stage 2 metric computation cannot be completed."""


def _is_timezone_aware(value: datetime) -> bool:
    return value.tzinfo is not None and value.tzinfo.utcoffset(value) is not None


def _normalize_activities(activities: list[Activity], *, as_of: datetime) -> list[Activity]:
    if not activities:
        raise MetricsError("No activities provided.")

    first_date = activities[0].date
    if not isinstance(first_date, datetime):
        raise MetricsError("Activity date must be a datetime.")

    normalized_dates_are_aware = _is_timezone_aware(first_date)

    if _is_timezone_aware(as_of) != normalized_dates_are_aware:
        expected_mode = "timezone-aware" if normalized_dates_are_aware else "naive"
        raise MetricsError(f"as_of must be {expected_mode} to match activity dates.")

    for activity in activities:
        if not isinstance(activity.date, datetime):
            raise MetricsError("Activity date must be a datetime.")

        if _is_timezone_aware(activity.date) != normalized_dates_are_aware:
            raise MetricsError("Activity dates must all be naive or all timezone-aware.")

        if activity.date > as_of:
            raise MetricsError("Activity date cannot be in the future relative to as_of.")

    return sorted(activities, key=lambda activity: activity.date)


def compute_metrics(activities: list[Activity], *, as_of: datetime) -> MetricsSnapshot:
    """Compute a Stage 2 metrics snapshot from parsed activities."""

    normalized = _normalize_activities(activities, as_of=as_of)
    last_activity = normalized[-1]

    return MetricsSnapshot(
        total_activities=len(normalized),
        total_distance_km=0.0,
        total_duration_min=0.0,
        average_heart_rate=None,
        average_training_load=None,
        hr_sample_count=0,
        training_load_sample_count=0,
        days_since_last_activity=0,
        last_activity=ActivitySummary(
            date=last_activity.date,
            distance_km=last_activity.distance_km,
            duration_min=last_activity.duration_min,
            avg_hr=last_activity.avg_hr,
            training_load=last_activity.training_load,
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


__all__ = ["MetricsError", "compute_metrics"]
