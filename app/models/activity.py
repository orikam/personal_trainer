"""Activity data model for Stage 1."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Activity:
    date: datetime
    distance_km: float
    duration_min: float
    avg_hr: Optional[int]
    training_load: Optional[float]
