"""System-level tests for the Stage 1 upload flow."""

from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.models.activity import Activity
from app.services.parser import parse_activity
from app.services.storage import save_uploaded_file


FIXED_NOW = datetime(2026, 3, 29, 12, 30, 45, tzinfo=timezone.utc)
FIT_FIXTURE_PATH = Path(__file__).resolve().parent.parent / "fixtures" / "sample_activity.fit"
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
    with stored_path.open("r", encoding="utf-8", newline="") as file_obj:
        activities = parse_activity(file_obj, stored_path.name)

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


def test_full_flow_fit_upload(tmp_path: Path) -> None:
    """Stored FIT uploads can be parsed into Activity objects."""

    uploads_dir = tmp_path / "data" / "uploads"
    fit_payload = FIT_FIXTURE_PATH.read_bytes()
    stored_path = save_uploaded_file(
        content=fit_payload,
        original_filename="run.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )
    with stored_path.open("rb") as file_obj:
        activities = parse_activity(file_obj, stored_path.name)

    assert stored_path == uploads_dir / "20260329T123045Z_run.fit"
    assert stored_path.read_bytes() == fit_payload
    assert len(activities) == 1
    assert activities[0].date == datetime(2026, 4, 2, 15, 5, 48)
    assert activities[0].distance_km == pytest.approx(6.49567)
    assert activities[0].duration_min == pytest.approx(36.75485)
    assert activities[0].avg_hr == 146
    assert activities[0].training_load == 3.7
