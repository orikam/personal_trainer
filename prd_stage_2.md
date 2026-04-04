# Stage 2 PRD: Metrics Engine

## Goal

Turn parsed `Activity` data into deterministic training metrics that Stage 3 can consume without re-reading raw uploads.

This PRD is implementation-ready for the current codebase and reflects the existing Stage 1 interfaces:

- `Activity` model in `app/models/activity.py`
- parser service in `app/services/parser.py`
- storage service in `app/services/storage.py`

Stage 2 stays strictly focused on deterministic metric computation.
It does not include recommendation logic, storage of derived metrics, or UI behavior.

---

## Architecture Decisions

### Public API

Add a single public service entrypoint:

`compute_metrics(activities: list[Activity], *, as_of: datetime) -> MetricsSnapshot`

Location:

- `app/services/metrics.py`

Rationale:

- `as_of` is required so metric computation is deterministic and testable.
- Stage 4 can inject "now" from orchestration.
- Stage 2 should not depend on wall-clock time internally.

### Error Type

Add:

- `MetricsError` in `app/services/metrics.py`

Use `MetricsError` for all Stage 2 validation and contract failures.

### Input Ordering Policy

`compute_metrics` accepts unsorted activities and sorts them internally by `activity.date` ascending.

Rationale:

- callers should not need to pre-sort data
- sorting is deterministic and cheap at current scale
- Stage 2 should normalize valid input rather than reject it

### Datetime Policy

The service supports either:

- all-naive datetimes
- all-timezone-aware datetimes

Mixed naive and aware datetimes in one call are invalid and must raise:

- `MetricsError("Activity dates must all be naive or all timezone-aware.")`

Future-dated activities are invalid relative to `as_of` and must raise:

- `MetricsError("Activity date cannot be in the future relative to as_of.")`

`as_of` must be comparable to all activity dates under the same naive/aware rule.

### Empty Input Policy

If `activities` is empty, raise:

- `MetricsError("No activities provided.")`

### Window Definitions

Trailing windows are defined relative to `as_of`:

- 7-day window: `activity.date <= as_of` and `activity.date > as_of - timedelta(days=7)`
- 14-day window: `activity.date <= as_of` and `activity.date > as_of - timedelta(days=14)`

These definitions must be used consistently everywhere in Stage 2.

### Aggregate Policy

Optional metrics behave as follows:

- `average_heart_rate`: arithmetic mean across activities where `avg_hr is not None`
- `average_training_load`: arithmetic mean across activities where `training_load is not None`
- if no samples exist for a metric, return `None`

Also expose sample counts so downstream stages can tell whether a mean is based on real data:

- `hr_sample_count`
- `training_load_sample_count`

### Recency Policy

`days_since_last_activity` is computed as:

`(as_of.date() - last_activity.date.date()).days`

The last activity is the most recent activity after normalization/sorting.

### Rest Gap Policy

`longest_recent_rest_gap_days` is computed from the trailing 14-day view.

It is the maximum whole-day gap between activity dates in that recent slice, including the gap between:

- the most recent recent-window activity and `as_of`

This metric is day-based, not hour-based.

### Intensity Policy

`recent_average_load`:

- arithmetic mean of `training_load` values in the 7-day window
- ignore activities with `training_load is None`
- return `None` if no 7-day load samples exist

`last_session_load_bucket` thresholds:

- `unknown`: last activity has no `training_load`
- `low`: load `< 40`
- `moderate`: load `>= 40` and `< 80`
- `high`: load `>= 80`

`rolling_load_trend` compares:

- current trailing 7-day average load
- previous 7-day average load for the immediately preceding 7-day block

Possible values:

- `insufficient_data`: either window has no load samples
- `up`: current average is more than 10% above previous
- `down`: current average is more than 10% below previous
- `flat`: otherwise

Threshold constants should live in `app/services/metrics.py` as module-level constants so later stages can reuse them.

### Service Boundary Policy

Stage 2 must remain read-only and pure with respect to application flow:

- no file I/O
- no storage writes
- no UI logic
- no recommendation decisions

It should only transform `Activity` inputs into a typed metrics result.

---

## Data Contract

Add a new metrics domain model module:

- `app/models/metrics.py`

Use frozen dataclasses.

### `ActivitySummary`

Purpose:

- capture the last activity summary in a stable, typed shape

Fields:

- `date: datetime`
- `distance_km: float`
- `duration_min: float`
- `avg_hr: int | None`
- `training_load: float | None`

### `MetricsSnapshot`

Purpose:

- single typed output for all Stage 2 metrics

Fields:

- `total_activities: int`
- `total_distance_km: float`
- `total_duration_min: float`
- `average_heart_rate: float | None`
- `average_training_load: float | None`
- `hr_sample_count: int`
- `training_load_sample_count: int`
- `days_since_last_activity: int`
- `last_activity: ActivitySummary`
- `seven_day_sessions: int`
- `seven_day_distance_km: float`
- `seven_day_duration_min: float`
- `fourteen_day_sessions: int`
- `fourteen_day_distance_km: float`
- `fourteen_day_duration_min: float`
- `longest_recent_rest_gap_days: int`
- `recent_average_load: float | None`
- `last_session_load_bucket: Literal["unknown", "low", "moderate", "high"]`
- `rolling_load_trend: Literal["insufficient_data", "down", "flat", "up"]`

This is the only public Stage 2 output object.

---

## File-Level Implementation Plan

### New Files

- `app/models/metrics.py`
- `app/services/metrics.py`
- `tests/unit/test_metrics.py`

### Existing Files To Update

- `app/models/__init__.py` if exports are needed
- `app/services/__init__.py` if exports are needed
- `tests/system/test_full_flow.py`
- `README.md`

---

## Step-by-Step Delivery Plan

## Step 1: Add Metrics Domain Model And Service Contract

### Implementation Checklist

- create `app/models/metrics.py`
- add frozen dataclasses `ActivitySummary` and `MetricsSnapshot`
- create `app/services/metrics.py`
- add `MetricsError`
- add public function signature `compute_metrics(activities: list[Activity], *, as_of: datetime) -> MetricsSnapshot`
- export new modules only if current import style requires it

### Testing

- basic construction tests only if useful
- otherwise cover the dataclasses through service tests

### Acceptance Criteria

- there is exactly one stable typed output for Stage 2
- the public entrypoint and error type are fixed before metric logic is added

### Definition Of Done

- Stage 2 type contract is final and will not need structural changes later in the stage

---

## Step 2: Implement Input Normalization And Validation

### Implementation Checklist

- add internal helper to normalize and sort activities ascending by `date`
- validate input is non-empty
- validate each activity has a `datetime` date
- validate all activity dates are either all naive or all aware
- validate `as_of` is compatible with the activity datetime mode
- validate no activity date is later than `as_of`

### Testing

Add parametrized unit tests for:

- empty list
- unsorted input becomes sorted internally
- mixed naive and aware activity dates
- incompatible `as_of`
- future-dated activity
- single valid activity

### Acceptance Criteria

- `compute_metrics` fails fast on invalid inputs with clear, stable messages
- all downstream helpers can assume valid sorted data

### Definition Of Done

- every metric helper can operate on a normalized ascending activity list without duplicating validation logic

---

## Step 3: Implement Aggregate Metrics

### Implementation Checklist

- compute `total_activities`
- compute `total_distance_km`
- compute `total_duration_min`
- compute `average_heart_rate`
- compute `average_training_load`
- compute `hr_sample_count`
- compute `training_load_sample_count`
- build `last_activity` from the latest normalized `Activity`

### Testing

Add unit tests for:

- multi-activity history with full optional data
- missing `avg_hr` values
- missing `training_load` values
- all optional values missing
- float comparisons using `pytest.approx`

### Acceptance Criteria

- aggregate values are deterministic
- optional values are ignored correctly when averages are computed
- `last_activity` exactly reflects the most recent input activity

### Definition Of Done

- Stage 2 aggregate outputs are complete and stable enough for downstream recommendation rules

---

## Step 4: Implement Recency And Consistency Metrics

### Implementation Checklist

- add helper(s) for 7-day and 14-day window filtering
- compute `days_since_last_activity`
- compute `seven_day_sessions`
- compute `seven_day_distance_km`
- compute `seven_day_duration_min`
- compute `fourteen_day_sessions`
- compute `fourteen_day_distance_km`
- compute `fourteen_day_duration_min`
- compute `longest_recent_rest_gap_days` using the 14-day slice

### Testing

Add unit tests for:

- no activity inside the 7-day window
- activity exactly on the 7-day boundary
- activity exactly on the 14-day boundary
- multiple sessions on the same day
- sparse history with a long recent rest gap
- `as_of` several days after the most recent activity

### Acceptance Criteria

- all recency metrics use one documented inclusion rule
- rest-gap logic is reproducible and test-backed

### Definition Of Done

- Stage 2 contains all recency and consistency metrics needed by Stage 3 fatigue and recovery rules

---

## Step 5: Implement Intensity Metrics

### Implementation Checklist

- compute `recent_average_load` from the 7-day window
- compute `last_session_load_bucket`
- compute previous 7-day load window
- compute `rolling_load_trend`
- define module-level threshold constants in `app/services/metrics.py`

### Testing

Add unit tests for:

- last session load missing
- low bucket
- moderate bucket boundary
- high bucket boundary
- trend `up`
- trend `down`
- trend `flat`
- trend `insufficient_data`

### Acceptance Criteria

- intensity outputs are explicit, typed, and deterministic
- trend behavior is stable around threshold boundaries

### Definition Of Done

- Stage 3 can consume intensity outputs without re-reading raw activities

---

## Step 6: Add Integration Coverage And Documentation

### Implementation Checklist

- extend `tests/system/test_full_flow.py`
- add CSV system test covering `save_uploaded_file -> parse_activity -> compute_metrics`
- add FIT system test covering `save_uploaded_file -> parse_activity -> compute_metrics`
- update `README.md` with Stage 2 scope and `compute_metrics(..., as_of=...)`
- run the full test suite with `pytest`

### Testing

- system test for CSV upload through metrics
- system test for FIT upload through metrics
- full regression run of existing Stage 1 tests

### Acceptance Criteria

- Stage 2 works against real parsed `Activity` objects
- documentation matches the implemented contract
- Stage 1 behavior remains intact

### Definition Of Done

- Stage 2 is complete, tested, documented, and ready for Stage 3

---

## Required Test Matrix

Create `tests/unit/test_metrics.py` with at least the following coverage:

- valid single activity
- valid multi-activity history
- unsorted input
- empty input
- future-dated input
- mixed naive and aware datetimes
- incompatible `as_of`
- missing heart rate samples
- missing training load samples
- no 7-day sessions
- 7-day boundary inclusion behavior
- 14-day boundary inclusion behavior
- longest recent rest gap
- last session load bucket thresholds
- rolling trend `up`
- rolling trend `down`
- rolling trend `flat`
- rolling trend `insufficient_data`
- recent average load with no samples

System coverage in `tests/system/test_full_flow.py` must include:

- CSV upload to metrics
- FIT upload to metrics

---

## Metric Semantics Summary

### Aggregate Metrics

- `total_activities`: count of all normalized activities
- `total_distance_km`: sum of `distance_km`
- `total_duration_min`: sum of `duration_min`
- `average_heart_rate`: mean over activities with heart-rate data
- `average_training_load`: mean over activities with training-load data

### Recency Metrics

- `days_since_last_activity`: whole-day difference between `as_of.date()` and most recent activity date
- `last_activity`: typed summary of the most recent activity
- `seven_day_*`: trailing 7-day totals and count
- `fourteen_day_*`: trailing 14-day totals and count

### Consistency Metrics

- `seven_day_sessions`: sessions in last 7 days
- `fourteen_day_sessions`: sessions in last 14 days
- `longest_recent_rest_gap_days`: maximum day gap inside the trailing 14-day recent slice, including gap to `as_of`

### Intensity Metrics

- `recent_average_load`: average training load in the trailing 7-day window
- `last_session_load_bucket`: bucketed most recent training load
- `rolling_load_trend`: comparison between current and previous 7-day load averages

---

## Overall Definition Of Done For Stage 2

Stage 2 is complete only when all of the following are true:

- `MetricsSnapshot` exists and is the only public Stage 2 output
- `compute_metrics(..., as_of=...)` is implemented
- all metrics listed in the Stage 2 PRD are present
- invalid input behavior is explicit and covered by tests
- unit tests and system tests pass
- `README.md` is updated
- Stage 3 can consume Stage 2 outputs without changing raw parsing behavior

---

## Non-Goals

The following are explicitly out of scope for Stage 2:

- recommendation logic
- threshold personalization
- persistence of computed metrics
- UI/dashboard rendering
- AI/LLM integration
- any mutation of Stage 1 parser or storage responsibilities beyond integration wiring in tests
