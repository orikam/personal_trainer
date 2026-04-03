"""System-level test for the Stage 1 CSV upload flow."""

from datetime import datetime, timezone
from pathlib import Path

from app.models.activity import Activity
from app.services.parser import parse_activity
from app.services.storage import save_uploaded_file


FIXED_NOW = datetime(2026, 3, 29, 12, 30, 45, tzinfo=timezone.utc)
CSV_PAYLOAD = (
    b"date,distance_km,duration_min,avg_hr,training_load\n"
    b"2026-03-28T07:15:00,10.5,52,148,83.4\n"
)


def fixed_now() -> datetime:
    return FIXED_NOW


def test_full_flow_csv_upload(tmp_path: Path) -> None:
    """Stored CSV uploads can be parsed into Activity objects."""

    uploads_dir = tmp_path / "data" / "uploads"
    stored_path = save_uploaded_file(
        content=CSV_PAYLOAD,
        original_filename="run.csv",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )
    activities = parse_activity(stored_path)

    assert stored_path == uploads_dir / "20260329T123045Z_run.csv"
    assert stored_path.read_bytes() == CSV_PAYLOAD
    assert activities == [
        Activity(
            date=datetime(2026, 3, 28, 7, 15, 0),
            distance_km=10.5,
            duration_min=52.0,
            avg_hr=148,
            training_load=83.4,
        )
    ]
