"""Activity data model for Stage 1."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Activity:
    """Parsed activity summary used across parsing, storage, and tests."""

    date: datetime
    distance_km: float
    duration_min: float
    avg_hr: int | None
    training_load: float | None
