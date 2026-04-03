"""CSV and FIT parsing service for Stage 1 activity uploads."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import TextIO

from fitparse import FitFile

from app.models.activity import Activity


REQUIRED_COLUMNS = ("date", "distance_km", "duration_min")


class ParserError(ValueError):
    """Raised when uploaded activity data cannot be parsed."""


def parse_csv(file_obj: TextIO) -> list[Activity]:
    """Parse CSV activity data from a text stream into Activity objects."""

    reader = csv.DictReader(file_obj)
    fieldnames = reader.fieldnames
    if not fieldnames:
        raise ParserError("CSV file is empty or missing a header row.")

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
    if missing_columns:
        missing = ", ".join(missing_columns)
        raise ParserError(f"CSV is missing required columns: {missing}.")

    activities: list[Activity] = []
    for row_number, row in enumerate(reader, start=2):
        activities.append(_parse_row(row, row_number))

    if not activities:
        raise ParserError("CSV file contains no activity rows.")

    return activities


def parse_fit(file_obj: object) -> list[Activity]:
    """Parse FIT activity data from a binary stream using session summaries only."""

    try:
        fitfile = FitFile(file_obj)
        activities: list[Activity] = []

        for session in fitfile.get_messages("session"):
            data = {}
            for field in session:
                data[field.name] = field.value

            activity = _build_fit_activity(data)
            if activity is not None:
                activities.append(activity)
    except ParserError:
        raise
    except Exception as exc:
        raise ParserError("Corrupted FIT file") from exc

    if not activities:
        raise ParserError("FIT file contains no valid sessions.")

    return activities


def parse_activity(source: TextIO | Path | str) -> list[Activity]:
    """Parse activity data from a stream or supported file path."""

    if hasattr(source, "read"):
        source_name = getattr(source, "name", "")
        if str(source_name).lower().endswith(".fit"):
            return parse_fit(source)
        return parse_csv(source)

    file_path = Path(source)
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        with file_path.open("r", encoding="utf-8", newline="") as file_obj:
            return parse_csv(file_obj)
    if suffix == ".fit":
        with file_path.open("rb") as file_obj:
            return parse_fit(file_obj)

    raise ParserError("Unsupported file type.")


def _parse_row(row: dict[str, str | None], row_number: int) -> Activity:
    return Activity(
        date=_parse_iso_datetime(_require_value(row, "date", row_number), row_number),
        distance_km=_parse_float(
            _require_value(row, "distance_km", row_number),
            field_name="distance_km",
            row_number=row_number,
            minimum=0.0,
            minimum_inclusive=True,
        ),
        duration_min=_parse_float(
            _require_value(row, "duration_min", row_number),
            field_name="duration_min",
            row_number=row_number,
            minimum=0.0,
            minimum_inclusive=False,
        ),
        avg_hr=_parse_optional_int(
            row.get("avg_hr"),
            field_name="avg_hr",
            row_number=row_number,
            minimum=0,
            minimum_inclusive=False,
        ),
        training_load=_parse_optional_float(
            row.get("training_load"),
            field_name="training_load",
            row_number=row_number,
            minimum=0.0,
            minimum_inclusive=True,
        ),
    )


def _build_fit_activity(data: dict[str, object]) -> Activity | None:
    date = data.get("start_time") or data.get("timestamp")
    duration_min = data.get("total_timer_time", 0) / 60

    if date is None or duration_min == 0:
        return None

    return Activity(
        date=date,
        distance_km=data.get("total_distance", 0) / 1000,
        duration_min=duration_min,
        avg_hr=data.get("avg_heart_rate"),
        training_load=data.get("total_training_effect"),
    )


def _require_value(row: dict[str, str | None], field_name: str, row_number: int) -> str:
    value = row.get(field_name)
    if value is None or value.strip() == "":
        raise ParserError(f"Row {row_number}: '{field_name}' is required.")
    return value.strip()


def _parse_iso_datetime(value: str, row_number: int) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise ParserError(f"Row {row_number}: invalid ISO date '{value}'.") from exc


def _parse_float(
    value: str,
    *,
    field_name: str,
    row_number: int,
    minimum: float,
    minimum_inclusive: bool,
) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ParserError(f"Row {row_number}: invalid {field_name} '{value}'.") from exc

    if minimum_inclusive and parsed < minimum:
        raise ParserError(f"Row {row_number}: {field_name} must be >= {minimum}.")
    if not minimum_inclusive and parsed <= minimum:
        raise ParserError(f"Row {row_number}: {field_name} must be > {minimum}.")
    return parsed


def _parse_optional_float(
    value: str | None,
    *,
    field_name: str,
    row_number: int,
    minimum: float,
    minimum_inclusive: bool,
) -> float | None:
    if value is None or value.strip() == "":
        return None
    return _parse_float(
        value.strip(),
        field_name=field_name,
        row_number=row_number,
        minimum=minimum,
        minimum_inclusive=minimum_inclusive,
    )


def _parse_int(
    value: str,
    *,
    field_name: str,
    row_number: int,
    minimum: int,
    minimum_inclusive: bool,
) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ParserError(f"Row {row_number}: invalid {field_name} '{value}'.") from exc

    if minimum_inclusive and parsed < minimum:
        raise ParserError(f"Row {row_number}: {field_name} must be >= {minimum}.")
    if not minimum_inclusive and parsed <= minimum:
        raise ParserError(f"Row {row_number}: {field_name} must be > {minimum}.")
    return parsed


def _parse_optional_int(
    value: str | None,
    *,
    field_name: str,
    row_number: int,
    minimum: int,
    minimum_inclusive: bool,
) -> int | None:
    if value is None or value.strip() == "":
        return None
    return _parse_int(
        value.strip(),
        field_name=field_name,
        row_number=row_number,
        minimum=minimum,
        minimum_inclusive=minimum_inclusive,
    )
