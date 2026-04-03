"""Unit tests for the Stage 1 storage service."""

from datetime import datetime, timezone
from pathlib import Path

from app.services.storage import save_uploaded_file


FIXED_NOW = datetime(2026, 3, 29, 12, 30, 45, tzinfo=timezone.utc)


def fixed_now() -> datetime:
    return FIXED_NOW


def test_file_is_saved_correctly(tmp_path: Path) -> None:
    """Storage persists the upload with a timestamped filename."""

    uploads_dir = tmp_path / "data" / "uploads"
    saved_path = save_uploaded_file(
        content=b"fit-bytes",
        original_filename="garmin_export.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )

    assert saved_path == uploads_dir / "20260329T123045Z_garmin_export.fit"
    assert saved_path.exists()



def test_directory_is_created_automatically(tmp_path: Path) -> None:
    """Storage creates the upload directory when it is missing."""

    uploads_dir = tmp_path / "missing" / "uploads"

    save_uploaded_file(
        content=b"payload",
        original_filename="activity.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )

    assert uploads_dir.is_dir()



def test_content_is_preserved_exactly(tmp_path: Path) -> None:
    """Storage writes binary content without modification."""

    uploads_dir = tmp_path / "data" / "uploads"
    content = b"\x00\x01\x02garmin\xff\n\r"
    saved_path = save_uploaded_file(
        content=content,
        original_filename="activity.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )

    assert saved_path.read_bytes() == content



def test_filename_is_sanitized(tmp_path: Path) -> None:
    """Storage replaces unsafe filename characters."""

    uploads_dir = tmp_path / "data" / "uploads"
    saved_path = save_uploaded_file(
        content=b"payload",
        original_filename="garmin export(1)#?.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )

    assert saved_path.name == "20260329T123045Z_garmin_export_1_.fit"



def test_returned_path_points_to_saved_file(tmp_path: Path) -> None:
    """Storage returns the exact persisted file path."""

    uploads_dir = tmp_path / "data" / "uploads"
    returned_path = save_uploaded_file(
        content=b"payload",
        original_filename="session.fit",
        uploads_dir=uploads_dir,
        now_provider=fixed_now,
    )

    expected_path = uploads_dir / "20260329T123045Z_session.fit"

    assert returned_path.samefile(expected_path)
