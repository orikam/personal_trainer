"""Unit tests for the Stage 1 activity parser."""

from datetime import datetime
from io import BytesIO, StringIO
from typing import Any
from unittest.mock import Mock

import pytest

from app.models.activity import Activity
from app.services import parser
from app.services.parser import ParserError, parse_activity, parse_csv, parse_fit


class FakeField:
    def __init__(self, name: str, value: Any) -> None:
        self.name = name
        self.value = value


class GuardedFitFile:
    def __init__(self, sessions: list[list[FakeField]]) -> None:
        self._sessions = sessions

    def get_messages(self, name: str):
        assert name == "session"
        return self._sessions

    def __getattr__(self, name: str) -> Any:
        if name in {"record", "lap", "event"}:
            raise AssertionError(f"Unexpected access to {name} messages")
        raise AttributeError(name)


def make_session(**values: Any) -> list[FakeField]:
    return [FakeField(name, value) for name, value in values.items()]


@pytest.fixture
def csv_stream() -> Any:
    def _build_csv(*rows: str, header: str = "date,distance_km,duration_min,avg_hr,training_load") -> StringIO:
        content = "\n".join((header, *rows))
        return StringIO(f"{content}\n")

    return _build_csv


@pytest.fixture
def fit_builder(monkeypatch: pytest.MonkeyPatch) -> Any:
    def _build_fit(*sessions: list[FakeField]) -> Mock:
        fitfile_ctor = Mock(return_value=GuardedFitFile(list(sessions)))
        monkeypatch.setattr(parser, "FitFile", fitfile_ctor)
        return fitfile_ctor

    return _build_fit


def test_parse_csv_parses_valid_rows(csv_stream: Any) -> None:
    activities = parse_csv(
        csv_stream(
            "2026-03-28T07:15:00,10.5,52,148,83.4",
            "2026-03-29T08:00:00,5.0,30,150,40.0",
        )
    )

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
            duration_min=30.0,
            avg_hr=150,
            training_load=40.0,
        ),
    ]


def test_parse_csv_rejects_missing_required_columns(csv_stream: Any) -> None:
    with pytest.raises(ParserError, match=r"CSV is missing required columns: duration_min\."):
        parse_csv(csv_stream("2026-03-28T07:15:00,10.5", header="date,distance_km"))


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("not-a-date,10.5,52,148,83.4", r"Row 2: invalid ISO date 'not-a-date'\."),
        ("2026-03-28T07:15:00,abc,52,148,83.4", r"Row 2: invalid distance_km 'abc'\."),
        ("2026-03-28T07:15:00,-1,52,148,83.4", r"Row 2: distance_km must be >= 0.0\."),
        ("2026-03-28T07:15:00,10.5,0,148,83.4", r"Row 2: duration_min must be > 0.0\."),
        ("2026-03-28T07:15:00,10.5,52,0,83.4", r"Row 2: avg_hr must be > 0\."),
        ("2026-03-28T07:15:00,10.5,52,148,-1", r"Row 2: training_load must be >= 0.0\."),
    ],
)
def test_parse_csv_rejects_invalid_values(csv_stream: Any, row: str, message: str) -> None:
    with pytest.raises(ParserError, match=message):
        parse_csv(csv_stream(row))


def test_parse_csv_rejects_empty_file() -> None:
    with pytest.raises(ParserError, match=r"CSV file is empty or missing a header row\."):
        parse_csv(StringIO(""))


def test_parse_csv_optional_fields_become_none(csv_stream: Any) -> None:
    activity = parse_csv(csv_stream("2026-03-28T07:15:00,10.5,52, ,"))[0]

    assert activity == Activity(
        date=datetime(2026, 3, 28, 7, 15, 0),
        distance_km=10.5,
        duration_min=52.0,
        avg_hr=None,
        training_load=None,
    )


def test_parse_fit_parses_valid_session(fit_builder: Any) -> None:
    fitfile_ctor = fit_builder(
        make_session(
            start_time=datetime(2026, 3, 28, 7, 15, 0),
            total_distance=10500.0,
            total_timer_time=3120.0,
            avg_heart_rate=148,
            total_training_effect=83.4,
        )
    )

    activities = parse_fit(BytesIO(b"fit-bytes"))

    fitfile_ctor.assert_called_once()
    assert activities == [
        Activity(
            date=datetime(2026, 3, 28, 7, 15, 0),
            distance_km=10.5,
            duration_min=52.0,
            avg_hr=148,
            training_load=83.4,
        )
    ]


def test_parse_fit_parses_multiple_sessions(fit_builder: Any) -> None:
    fit_builder(
        make_session(
            start_time=datetime(2026, 3, 28, 7, 15, 0),
            total_distance=10000.0,
            total_timer_time=3000.0,
            avg_heart_rate=145,
            total_training_effect=75.0,
        ),
        make_session(
            timestamp=datetime(2026, 3, 29, 8, 0, 0),
            total_distance=5000.0,
            total_timer_time=1800.0,
            avg_heart_rate=150,
            total_training_effect=40.0,
        ),
    )

    activities = parse_fit(BytesIO(b"fit-bytes"))

    assert activities == [
        Activity(
            date=datetime(2026, 3, 28, 7, 15, 0),
            distance_km=10.0,
            duration_min=50.0,
            avg_hr=145,
            training_load=75.0,
        ),
        Activity(
            date=datetime(2026, 3, 29, 8, 0, 0),
            distance_km=5.0,
            duration_min=30.0,
            avg_hr=150,
            training_load=40.0,
        ),
    ]


def test_parse_fit_missing_optional_fields_become_none(fit_builder: Any) -> None:
    fit_builder(
        make_session(
            start_time=datetime(2026, 3, 28, 7, 15, 0),
            total_distance=10500.0,
            total_timer_time=3120.0,
        )
    )

    activity = parse_fit(BytesIO(b"fit-bytes"))[0]

    assert activity.avg_hr is None
    assert activity.training_load is None


def test_parse_fit_rejects_missing_date(fit_builder: Any) -> None:
    fit_builder(make_session(total_distance=10500.0, total_timer_time=3120.0))

    with pytest.raises(ParserError, match=r"FIT file contains no valid sessions\."):
        parse_fit(BytesIO(b"fit-bytes"))


def test_parse_fit_rejects_zero_duration(fit_builder: Any) -> None:
    fit_builder(make_session(start_time=datetime(2026, 3, 28, 7, 15, 0), total_distance=10500.0))

    with pytest.raises(ParserError, match=r"FIT file contains no valid sessions\."):
        parse_fit(BytesIO(b"fit-bytes"))


def test_parse_fit_wraps_corrupted_file_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parser, "FitFile", Mock(side_effect=ValueError("bad fit")))

    with pytest.raises(ParserError, match=r"Corrupted FIT file"):
        parse_fit(BytesIO(b"not-a-fit"))


def test_parse_activity_dispatches_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = [Mock(spec=Activity)]
    parse_csv_mock = Mock(return_value=expected)
    parse_fit_mock = Mock()
    file_obj = StringIO("date,distance_km,duration_min\n2026-03-28T07:15:00,10.5,52\n")

    monkeypatch.setattr(parser, "parse_csv", parse_csv_mock)
    monkeypatch.setattr(parser, "parse_fit", parse_fit_mock)

    result = parse_activity(file_obj, "WORKOUT.CSV")

    assert result == expected
    parse_csv_mock.assert_called_once_with(file_obj)
    parse_fit_mock.assert_not_called()


def test_parse_activity_dispatches_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = [Mock(spec=Activity)]
    parse_csv_mock = Mock()
    parse_fit_mock = Mock(return_value=expected)
    file_obj = BytesIO(b"fit-bytes")

    monkeypatch.setattr(parser, "parse_csv", parse_csv_mock)
    monkeypatch.setattr(parser, "parse_fit", parse_fit_mock)

    result = parse_activity(file_obj, "WORKOUT.FIT")

    assert result == expected
    parse_fit_mock.assert_called_once_with(file_obj)
    parse_csv_mock.assert_not_called()


def test_parse_activity_rejects_unsupported_extension() -> None:
    with pytest.raises(ParserError, match=r"Unsupported file type\."):
        parse_activity(BytesIO(b"unsupported"), "workout.gpx")
