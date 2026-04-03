"""Storage service for Stage 1 uploads."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

DEFAULT_UPLOADS_DIR = Path("data/uploads")
_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def save_uploaded_file(
    content: bytes,
    original_filename: str,
    uploads_dir: Path = DEFAULT_UPLOADS_DIR,
    now_provider: Callable[[], datetime] | None = None,
) -> Path:
    """Persist uploaded bytes under a timestamped, sanitized filename."""

    timestamp = _format_timestamp((now_provider or _utc_now)())
    sanitized_filename = _sanitize_filename(original_filename)

    uploads_dir.mkdir(parents=True, exist_ok=True)
    saved_path = uploads_dir / f"{timestamp}_{sanitized_filename}"
    saved_path.write_bytes(content)

    return saved_path


def _utc_now() -> datetime:
    """Return the current UTC time."""

    return datetime.now(timezone.utc)


def _format_timestamp(value: datetime) -> str:
    """Format a datetime as the UTC timestamp prefix used for saved uploads."""

    return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _sanitize_filename(original_filename: str) -> str:
    """Collapse an uploaded filename into a filesystem-safe basename."""

    filename = Path(original_filename).name.strip()
    filename = filename.replace(" ", "_")
    filename = _UNSAFE_FILENAME_CHARS.sub("_", filename)
    filename = re.sub(r"_+", "_", filename).lstrip("._")

    return filename or "upload"
