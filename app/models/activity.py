"""Activity domain model placeholders for Stage 1."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class Activity:
    """Minimal activity representation parsed from an upload."""

    source_path: Path
    source_type: str
    metadata: dict[str, Any] = field(default_factory=dict)