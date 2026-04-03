"""Unit tests for the Stage 1 activity parser."""

from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from app.models.activity import Activity
from app.services import parser
from app.services.parser import ParserError, parse_activity, parse_fit


FIXTURE_PATH = Path(__file__).resolve().parent.parent / "fixtures" / "sample_activity.fit"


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


def test_parse_fit_returns_activity_from_session_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    fit_file = GuardedFitFile(
        [
            make_session(
                start_time=datetime(2026, 3, 28, 7, 15, 0),
                total_distance=10500.0,
                total_timer_time=3120.0,
                avg_heart_rate=148,
                total_training_effect=83.4,
            )
        ]
    )
    fitfile_ctor = Mock(return_value=fit_file)
    monkeypatch.setattr(parser, "FitFile", fitfile_ctor)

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


def test_parse_fit_returns_multiple_activities_for_multiple_sessions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        parser,
        "FitFile",
        Mock(
            return_value=GuardedFitFile(
                [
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
                ]
            )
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


def test_parse_fit_missing_optional_fields_become_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        parser,
        "FitFile",
        Mock(
            return_value=GuardedFitFile(
                [
                    make_session(
                        start_time=datetime(2026, 3, 28, 7, 15, 0),
                        total_distance=10500.0,
                        total_timer_time=3120.0,
                    )
                ]
            )
        ),
    )

    activity = parse_fit(BytesIO(b"fit-bytes"))[0]

    assert activity.avg_hr is None
    assert activity.training_load is None


def test_parse_fit_rejects_session_missing_date(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        parser,
        "FitFile",
        Mock(return_value=GuardedFitFile([make_session(total_distance=10500.0, total_timer_time=3120.0)])),
    )

    with pytest.raises(ParserError, match="contains no valid sessions"):
        parse_fit(BytesIO(b"fit-bytes"))


def test_parse_fit_rejects_session_with_zero_duration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        parser,
        "FitFile",
        Mock(
            return_value=GuardedFitFile(
                [make_session(start_time=datetime(2026, 3, 28, 7, 15, 0), total_distance=10500.0)]
            )
        ),
    )

    with pytest.raises(ParserError, match="contains no valid sessions"):
        parse_fit(BytesIO(b"fit-bytes"))


def test_parse_fit_wraps_corrupted_fit_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parser, "FitFile", Mock(side_effect=ValueError("bad fit")))

    with pytest.raises(ParserError, match="Corrupted FIT file"):
        parse_fit(BytesIO(b"not-a-fit"))


def test_parse_fit_reads_real_fixture() -> None:
    with FIXTURE_PATH.open("rb") as file_obj:
        activities = parse_fit(file_obj)

    assert len(activities) == 1
    assert activities[0].date == datetime(2026, 4, 2, 15, 5, 48)
    assert activities[0].distance_km == pytest.approx(6.49567)
    assert activities[0].duration_min == pytest.approx(36.75485)
    assert activities[0].avg_hr == 146
    assert activities[0].training_load == 3.7


def test_parse_activity_dispatches_real_fit_fixture() -> None:
    with FIXTURE_PATH.open("rb") as file_obj:
        activities = parse_activity(file_obj, FIXTURE_PATH.name)

    assert len(activities) == 1
    assert activities[0].date == datetime(2026, 4, 2, 15, 5, 48)
    assert activities[0].distance_km == pytest.approx(6.49567)
    assert activities[0].duration_min == pytest.approx(36.75485)
    assert activities[0].avg_hr == 146
    assert activities[0].training_load == 3.7


def test_parse_activity_dispatches_to_csv_parser(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_parse_activity_dispatches_to_fit_parser(monkeypatch: pytest.MonkeyPatch) -> None:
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
    with pytest.raises(ParserError, match="Unsupported file type"):
        parse_activity(BytesIO(b"unsupported"), "workout.gpx")
