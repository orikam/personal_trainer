"""System-level placeholder test for the Stage 1 upload flow."""

from datetime import datetime
from pathlib import Path

from app.services.parser import parse_activity
from app.services.storage import save_raw_upload


def test_full_flow_placeholder() -> None:
    """Raw uploads can be routed through storage and parsing placeholders."""

    source_path = Path("run.fit")
    stored_path = save_raw_upload(source_path, Path("data/uploads"))
    activity = parse_activity(stored_path)

    assert stored_path == Path("data/uploads/run.fit")
    assert activity.date == datetime.min
    assert activity.distance_km == 0.0
    assert activity.duration_min == 0.0
    assert activity.avg_hr is None
    assert activity.training_load is None
