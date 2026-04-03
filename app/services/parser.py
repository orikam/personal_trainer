"""Parsing service placeholders for Stage 1 uploads."""

from pathlib import Path

from app.models.activity import Activity


def parse_activity(file_path: Path) -> Activity:
    """Return a placeholder Activity for a raw uploaded file."""

    return Activity(source_path=file_path, source_type=file_path.suffix.lower())