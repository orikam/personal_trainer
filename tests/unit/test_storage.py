"""Unit tests for the Stage 1 storage placeholder."""

from pathlib import Path

from app.services.storage import save_raw_upload


def test_save_raw_upload_returns_target_path() -> None:
    """Storage returns the target upload path for a raw file."""

    target_path = save_raw_upload(Path("session.csv"), Path("data/uploads"))

    assert target_path == Path("data/uploads/session.csv")