"""Unit tests for the Stage 1 CSV parser."""

from datetime import datetime
from io import StringIO

import pytest

from app.models.activity import Activity
from app.services.parser import ParserError, parse_csv


def test_parse_csv_returns_activities() -> None:
    csv_data = StringIO(
        "date,distance_km,duration_min,avg_hr,training_load\n"
        "2026-03-28T07:15:00,10.5,52,148,83.4\n"
        "2026-03-29T08:00:00,5.0,27,,\n"
    )

    activities = parse_csv(csv_data)

    assert activities == [
        Activity(
            date=datetime(2026, 3, 28, 7, 15, 0),
            distance_km=10.5,
            duration_min=52.0,
            avg_hr=148,
            training_load=83.4,
        ),
        Activity(
            date=datetime(2026, 3, 29, 8, 0, 0),
            distance_km=5.0,
            duration_min=27.0,
            avg_hr=None,
            training_load=None,
        ),
    ]



def test_missing_required_columns_raises_parser_error() -> None:
    csv_data = StringIO("date,distance_km\n2026-03-28T07:15:00,10.5\n")

    with pytest.raises(ParserError, match="missing required columns: duration_min"):
        parse_csv(csv_data)



def test_invalid_date_raises_parser_error() -> None:
    csv_data = StringIO(
        "date,distance_km,duration_min\n"
        "03/28/2026,10.5,52\n"
    )

    with pytest.raises(ParserError, match="invalid ISO date"):
        parse_csv(csv_data)



def test_negative_distance_raises_parser_error() -> None:
    csv_data = StringIO(
        "date,distance_km,duration_min\n"
        "2026-03-28T07:15:00,-1,52\n"
    )

    with pytest.raises(ParserError, match=r"distance_km must be >= 0.0"):
        parse_csv(csv_data)



def test_zero_or_negative_duration_raises_parser_error() -> None:
    zero_duration = StringIO(
        "date,distance_km,duration_min\n"
        "2026-03-28T07:15:00,10.5,0\n"
    )
    negative_duration = StringIO(
        "date,distance_km,duration_min\n"
        "2026-03-28T07:15:00,10.5,-5\n"
    )

    with pytest.raises(ParserError, match=r"duration_min must be > 0.0"):
        parse_csv(zero_duration)

    with pytest.raises(ParserError, match=r"duration_min must be > 0.0"):
        parse_csv(negative_duration)



def test_invalid_avg_hr_raises_parser_error() -> None:
    csv_data = StringIO(
        "date,distance_km,duration_min,avg_hr\n"
        "2026-03-28T07:15:00,10.5,52,0\n"
    )

    with pytest.raises(ParserError, match=r"avg_hr must be > 0"):
        parse_csv(csv_data)



def test_invalid_training_load_raises_parser_error() -> None:
    csv_data = StringIO(
        "date,distance_km,duration_min,training_load\n"
        "2026-03-28T07:15:00,10.5,52,-3\n"
    )

    with pytest.raises(ParserError, match=r"training_load must be >= 0.0"):
        parse_csv(csv_data)



def test_empty_optional_fields_become_none() -> None:
    csv_data = StringIO(
        "date,distance_km,duration_min,avg_hr,training_load\n"
        "2026-03-28T07:15:00,10.5,52, , \n"
    )

    activity = parse_csv(csv_data)[0]

    assert activity.avg_hr is None
    assert activity.training_load is None



def test_empty_file_raises_parser_error() -> None:
    csv_data = StringIO("")

    with pytest.raises(ParserError, match="empty or missing a header row"):
        parse_csv(csv_data)



def test_header_only_csv_raises_parser_error() -> None:
    csv_data = StringIO("date,distance_km,duration_min\n")

    with pytest.raises(ParserError, match="contains no activity rows"):
        parse_csv(csv_data)
