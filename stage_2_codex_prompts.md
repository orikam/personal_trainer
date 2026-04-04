# Stage 2 Codex Prompts

Use these prompts one step at a time. Each prompt assumes the current workspace is the repo root and that Codex should inspect the existing code before editing.

---

## Prompt 1: Step 1 - Metrics Domain Model And Service Contract

Implement Step 1 from `prd_stage_2.md` in this repository.

Scope:
- create `app/models/metrics.py`
- add frozen dataclasses `ActivitySummary` and `MetricsSnapshot`
- create `app/services/metrics.py`
- add `MetricsError`
- add the public function signature `compute_metrics(activities: list[Activity], *, as_of: datetime) -> MetricsSnapshot`
- update package exports only if needed by the current import style

Architecture constraints:
- do not add recommendation logic
- do not add storage or UI behavior
- keep Stage 2 read-only and deterministic
- follow the exact data contract and field names from `prd_stage_2.md`
- use ASCII only unless an existing file already requires otherwise

Before editing:
- inspect `app/models/activity.py`
- inspect `app/services/parser.py`
- inspect `app/services/storage.py`
- inspect `prd_stage_2.md`

Implementation details:
- `MetricsSnapshot` must be the only public Stage 2 output type
- use `Literal` types for:
  - `last_session_load_bucket`: `unknown`, `low`, `moderate`, `high`
  - `rolling_load_trend`: `insufficient_data`, `down`, `flat`, `up`
- keep `compute_metrics` as a contract stub if metric logic is not yet implemented in this step
- if you need a temporary body, make it minimal and explicit

Testing:
- add or update tests only if needed to validate the contract shape
- do not implement the full metric behavior yet

Acceptance criteria:
- there is one stable typed output for Stage 2
- `MetricsError` exists
- `compute_metrics` exists with the correct signature
- the new model and service files are in place and import correctly

Definition of done:
- the Stage 2 type contract is established and ready for metric implementation in later steps

At the end:
- summarize changed files
- summarize any assumptions
- report whether tests were run

---

## Prompt 2: Step 2 - Input Normalization And Validation

Implement Step 2 from `prd_stage_2.md` in this repository.

Scope:
- work inside `app/services/metrics.py`
- implement internal helpers to normalize and sort activities ascending by `date`
- validate input is non-empty
- validate each activity date is a `datetime`
- validate all activity dates are either all naive or all timezone-aware
- validate `as_of` is compatible with that datetime mode
- validate no activity date is later than `as_of`

Architecture constraints:
- unsorted input must be accepted and normalized, not rejected
- invalid input must raise `MetricsError`
- use the exact error messages from `prd_stage_2.md` where specified
- do not compute all business metrics yet beyond what is necessary to support validation flow

Before editing:
- inspect `app/services/metrics.py`
- inspect `app/models/activity.py`
- inspect `prd_stage_2.md`
- inspect existing testing style in `tests/unit/test_parser.py`

Implementation details:
- keep helpers private
- make downstream code able to assume a validated ascending activity list
- if `compute_metrics` still needs placeholder metric values after validation, keep them minimal and explicit until later steps complete the behavior

Testing:
- add parametrized unit tests in `tests/unit/test_metrics.py` for:
  - empty list
  - unsorted input becomes sorted internally
  - mixed naive and aware dates
  - incompatible `as_of`
  - future-dated activity
  - single valid activity

Acceptance criteria:
- `compute_metrics` fails fast on invalid inputs with clear messages
- normalization is covered by tests
- downstream metric helpers can rely on valid sorted input

Definition of done:
- all Stage 2 metric code can assume normalized validated inputs

At the end:
- summarize changed files
- summarize validation rules implemented
- report test results

---

## Prompt 3: Step 3 - Aggregate Metrics

Implement Step 3 from `prd_stage_2.md` in this repository.

Scope:
- extend `app/services/metrics.py`
- compute:
  - `total_activities`
  - `total_distance_km`
  - `total_duration_min`
  - `average_heart_rate`
  - `average_training_load`
  - `hr_sample_count`
  - `training_load_sample_count`
  - `last_activity`

Architecture constraints:
- use normalized validated activities from Step 2
- ignore missing optional values when computing averages
- if no samples exist for a mean, return `None`
- `last_activity` must be built from the most recent activity
- do not implement recency windows or intensity logic yet unless required by the current return shape

Before editing:
- inspect `app/models/metrics.py`
- inspect `app/services/metrics.py`
- inspect `prd_stage_2.md`

Implementation details:
- preserve deterministic behavior
- use `pytest.approx` in tests where float comparisons are appropriate
- keep the code straightforward and typed

Testing:
- add unit tests in `tests/unit/test_metrics.py` for:
  - multi-activity history with full data
  - missing `avg_hr` values
  - missing `training_load` values
  - all optional values missing
  - correct `last_activity`

Acceptance criteria:
- aggregate metrics are computed correctly
- averages ignore `None` values correctly
- sample counts are correct
- `last_activity` exactly mirrors the latest activity

Definition of done:
- aggregate outputs are stable and ready for Stage 3 consumers

At the end:
- summarize changed files
- summarize aggregate metric behavior
- report test results

---

## Prompt 4: Step 4 - Recency And Consistency Metrics

Implement Step 4 from `prd_stage_2.md` in this repository.

Scope:
- extend `app/services/metrics.py`
- add helper logic for trailing 7-day and 14-day windows
- compute:
  - `days_since_last_activity`
  - `seven_day_sessions`
  - `seven_day_distance_km`
  - `seven_day_duration_min`
  - `fourteen_day_sessions`
  - `fourteen_day_distance_km`
  - `fourteen_day_duration_min`
  - `longest_recent_rest_gap_days`

Architecture constraints:
- use the exact window rules from `prd_stage_2.md`
- 7-day window: `activity.date <= as_of` and `activity.date > as_of - timedelta(days=7)`
- 14-day window: `activity.date <= as_of` and `activity.date > as_of - timedelta(days=14)`
- `days_since_last_activity` is `(as_of.date() - last_activity.date.date()).days`
- `longest_recent_rest_gap_days` is based on whole-day gaps in the trailing 14-day slice, including the gap from the most recent recent-window activity to `as_of`

Before editing:
- inspect `app/services/metrics.py`
- inspect `prd_stage_2.md`

Implementation details:
- keep all window filtering logic consistent
- do not add recommendation logic
- keep behavior deterministic and thoroughly tested

Testing:
- add unit tests in `tests/unit/test_metrics.py` for:
  - no activity in 7-day window
  - activity exactly on the 7-day boundary
  - activity exactly on the 14-day boundary
  - multiple sessions on the same day
  - sparse history with long rest gaps
  - `as_of` several days after the most recent activity

Acceptance criteria:
- all recency metrics use one documented inclusion rule
- rest-gap logic is reproducible and test-backed

Definition of done:
- all recency and consistency metrics required by Stage 2 are implemented

At the end:
- summarize changed files
- summarize recency semantics implemented
- report test results

---

## Prompt 5: Step 5 - Intensity Metrics

Implement Step 5 from `prd_stage_2.md` in this repository.

Scope:
- extend `app/services/metrics.py`
- compute:
  - `recent_average_load`
  - `last_session_load_bucket`
  - `rolling_load_trend`
- add any private helpers needed for the previous 7-day load window
- define module-level threshold constants in `app/services/metrics.py`

Architecture constraints:
- use the exact thresholds from `prd_stage_2.md`
- `last_session_load_bucket`:
  - `unknown` if last activity has no `training_load`
  - `low` if load `< 40`
  - `moderate` if load `>= 40` and `< 80`
  - `high` if load `>= 80`
- `recent_average_load` uses only 7-day activities with non-null load
- `rolling_load_trend` compares current trailing 7-day average load vs immediately previous 7-day average load
- `rolling_load_trend` values:
  - `insufficient_data`
  - `up`
  - `down`
  - `flat`
- trend rules:
  - `up` if current is more than 10 percent above previous
  - `down` if current is more than 10 percent below previous
  - `flat` otherwise

Before editing:
- inspect `app/services/metrics.py`
- inspect `app/models/metrics.py`
- inspect `prd_stage_2.md`

Implementation details:
- keep constants explicit and reusable by later stages
- keep categorical outputs typed and deterministic
- do not change the public contract unless required by the PRD

Testing:
- add unit tests in `tests/unit/test_metrics.py` for:
  - last session load missing
  - low bucket
  - moderate bucket boundary
  - high bucket boundary
  - trend `up`
  - trend `down`
  - trend `flat`
  - trend `insufficient_data`
  - recent average load with no samples

Acceptance criteria:
- intensity outputs match the PRD exactly
- threshold behavior is stable around boundaries

Definition of done:
- Stage 2 intensity metrics are complete and ready for Stage 3

At the end:
- summarize changed files
- summarize intensity rules implemented
- report test results

---

## Prompt 6: Step 6 - Integration Coverage And Documentation

Implement Step 6 from `prd_stage_2.md` in this repository.

Scope:
- extend `tests/system/test_full_flow.py`
- add one CSV system test covering `save_uploaded_file -> parse_activity -> compute_metrics`
- add one FIT system test covering `save_uploaded_file -> parse_activity -> compute_metrics`
- update `README.md` with Stage 2 scope and the `compute_metrics(..., as_of=...)` contract
- run the full test suite

Architecture constraints:
- do not expand scope beyond Stage 2
- preserve Stage 1 behavior
- system tests must use real parsed `Activity` objects, not mocks

Before editing:
- inspect `tests/system/test_full_flow.py`
- inspect `README.md`
- inspect `app/services/metrics.py`
- inspect `prd_stage_2.md`

Implementation details:
- keep test fixtures aligned with existing repository style
- ensure CSV and FIT integration tests assert meaningful metrics, not just that the function returns
- keep the README concise and accurate

Testing:
- run the full suite with `pytest`
- confirm Stage 1 tests still pass
- confirm the new Stage 2 system tests pass

Acceptance criteria:
- Stage 2 is covered end-to-end for both CSV and FIT flows
- documentation reflects the real contract
- the full suite passes

Definition of done:
- Stage 2 is complete, tested, and documented

At the end:
- summarize changed files
- summarize integration coverage added
- include the `pytest` result

