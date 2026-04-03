"""System-level placeholder test for the Stage 1 upload flow."""

from datetime import datetime, timezone
from pathlib import Path

from app.services.parser import parse_activity
from app.services.storage import save_uploaded_file


FIXED_NOW = datetime(2026, 3, 29, 12, 30, 45, tzinfo=timezone.utc)


def fixed_now() -> datetime:
    return FIXED_NOW


def test_full_flow_placeholder(tmp_path: Path) -> None:
    """Raw uploads can be routed through storage and parsing placeholders."""

    uploads_dir = tmp_path / "data" / "uploads"
    stored_path = save_uploaded_file(
        content=b"fit-payload",
        original_filename="run.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )
    activity = parse_activity(stored_path)

    assert stored_path == uploads_dir / "20260329T123045Z_run.fit"
    assert stored_path.read_bytes() == b"fit-payload"
    assert activity.date == datetime.min
    assert activity.distance_km == 0.0
    assert activity.duration_min == 0.0
    assert activity.avg_hr is None
    assert activity.training_load is None
