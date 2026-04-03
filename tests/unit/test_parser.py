"""Unit tests for the Stage 1 parser placeholder."""

from datetime import datetime
from pathlib import Path

from app.models.activity import Activity
from app.services.parser import parse_activity


def test_parse_activity_returns_activity_placeholder() -> None:
    """Parser returns an Activity instance for a supported upload path."""

    activity = parse_activity(Path("sample.fit"))

    assert isinstance(activity, Activity)
    assert activity.date == datetime.min
    assert activity.distance_km == 0.0
    assert activity.duration_min == 0.0
    assert activity.avg_hr is None
    assert activity.training_load is None
