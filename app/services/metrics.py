"""Stage 2 metrics service contract."""

from __future__ import annotations

from datetime import datetime

from app.models.activity import Activity
from app.models.metrics import MetricsSnapshot


class MetricsError(ValueError):
    """Raised when Stage 2 metric computation cannot be completed."""


def compute_metrics(activities: list[Activity], *, as_of: datetime) -> MetricsSnapshot:
    """Compute a Stage 2 metrics snapshot from parsed activities."""

    del activities, as_of
    raise MetricsError("compute_metrics is not implemented yet.")


__all__ = ["MetricsError", "compute_metrics"]
