"""Parsing service placeholders for Stage 1 uploads."""

from datetime import datetime
from pathlib import Path

from app.models.activity import Activity


def parse_activity(file_path: Path) -> Activity:
    """Return a placeholder Activity for a raw uploaded file."""

    return Activity(
        date=datetime.min,
        distance_km=0.0,
        duration_min=0.0,
        avg_hr=None,
        training_load=None,
    )
