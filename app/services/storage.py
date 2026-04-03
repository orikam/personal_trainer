"""Storage service placeholders for Stage 1 uploads."""

from pathlib import Path


def save_raw_upload(source_path: Path, uploads_dir: Path) -> Path:
    """Return the intended storage path without persisting data yet."""

    return uploads_dir / source_path.name