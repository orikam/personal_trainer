# Garmin AI Trainer Full Implementation Plan

## Overview

This document defines the next implementation stages after Stage 1.
The current codebase already covers Stage 1 ingestion:

- upload `.csv` and `.fit` files
- save raw uploaded files
- parse uploads into `Activity` objects
- include unit and system tests

The next stages below are designed so each stage can be implemented, tested, and reviewed independently.

---

## Stage 2: Metrics Engine

### Goal
Turn parsed `Activity` data into deterministic training metrics.

### Small Tasks

1. Define metric outputs and service contracts.
2. Add a `metrics` domain model or typed result object.
3. Implement activity sorting and validation for metric input.
4. Implement basic aggregates:
   - total activities
   - total distance
   - total duration
   - average heart rate when available
   - average training load when available
5. Implement recency metrics:
   - days since last activity
   - last activity summary
   - 7-day totals
   - 14-day totals
6. Implement consistency metrics:
   - sessions in last 7 days
   - sessions in last 14 days
   - longest recent rest gap
7. Implement intensity metrics:
   - recent average load
   - last session load bucket
   - rolling load trend if enough data exists
8. Add clear error handling for:
   - empty activity list
   - unsorted inputs
   - invalid dates
9. Expose a single public service entrypoint such as `compute_metrics(activities)`.

### Testing

- Unit tests for each metric family
- Parametrized tests for edge cases
- Tests for missing optional values
- Tests for empty dataset
- Tests for single-activity and multi-activity histories
- System test: parse upload -> compute metrics

---

## Stage 3: Recommendation Engine

### Goal
Map computed metrics into `PUSH`, `GO EASY`, or `REST` using deterministic rules.

### Small Tasks

1. Define recommendation input contract from Stage 2 metrics.
2. Define recommendation output model:
   - status
   - reasons
   - supporting metrics
3. Specify rule precedence explicitly.
4. Implement hard-stop `REST` rules:
   - too many recent sessions
   - too little rest
   - unusually high recent load
5. Implement `GO EASY` rules:
   - moderate fatigue
   - moderate load accumulation
   - elevated recent intensity
6. Implement `PUSH` rules:
   - adequate rest
   - manageable recent load
   - sufficient recovery pattern
7. Add fallback/default behavior when data is sparse.
8. Add explanation generation so outputs are auditable.
9. Expose a single public entrypoint such as `generate_recommendation(metrics)`.

### Testing

- Unit tests per rule
- Boundary tests around thresholds
- Precedence tests where multiple rules match
- Sparse-data tests
- System test: upload -> parse -> metrics -> recommendation

---

## Stage 4: Application Service Layer

### Goal
Create one orchestrated pipeline for the full application flow.

### Small Tasks

1. Add an application-level service such as `process_upload(...)`.
2. Wire together storage, parsing, metrics, and recommendation.
3. Define a result DTO with:
   - saved file path
   - parsed activities
   - computed metrics
   - recommendation
4. Normalize errors into user-safe messages.
5. Keep service boundaries strict:
   - no UI logic in services
   - no storage in parser
   - no parsing in UI
6. Refactor repeated setup from tests into fixtures and helpers.

### Testing

- Unit tests for orchestration with mocks
- Failure-path tests for parser, storage, metrics, and recommendation errors
- End-to-end system tests for CSV and FIT
- Regression tests for expected returned structure

---

## Stage 5: Dashboard/UI

### Goal
Expose the full pipeline through a usable dashboard.

### Small Tasks

1. Define the UI entrypoint behavior in `app/main.py`.
2. Implement upload control for `.csv` and `.fit`.
3. Show upload and save status.
4. Show parsed activity preview.
5. Show metrics summary cards.
6. Show final recommendation prominently.
7. Show explanation text for recommendation.
8. Show validation and parsing errors clearly.
9. Keep UI thin by calling the application service only.

### Testing

- Unit tests for UI helper functions if present
- Service-backed integration tests where practical
- Manual acceptance checklist for upload, error states, and recommendation display

---

## Stage 6: Persistence of Parsed Results

### Goal
Avoid recomputing everything from raw uploads every time.

### Small Tasks

1. Define a local persistence format.
2. Add repository or service for saving parsed activities and computed results.
3. Add load-by-upload-id or latest-session retrieval.
4. Add schema or version handling.
5. Keep raw upload storage separate from derived data storage.

### Testing

- Unit tests for repository read and write behavior
- Corruption and version mismatch tests
- Integration tests for save and load roundtrip

---

## Stage 7: Personalization Baseline

### Goal
Move from generic thresholds to user-specific baselines without AI.

### Small Tasks

1. Add user profile inputs such as training frequency target.
2. Add baseline calculations from historical data.
3. Adjust recommendation thresholds based on history.
4. Add explicit fallback when history is too short.

### Testing

- Unit tests for baseline calculations
- Comparison tests showing personalized vs default outputs
- Regression tests for insufficient history

---

## Stage 8: AI/LLM Recommendation Layer

### Goal
Add optional AI explanation or recommendation enhancement on top of deterministic logic.

### Small Tasks

1. Keep deterministic recommendation as the source of truth.
2. Define prompt inputs from metrics and rule outputs.
3. Add AI explanation generation only.
4. Add guardrails so AI cannot output unsupported statuses.
5. Add config flags to disable AI cleanly.

### Testing

- Unit tests for prompt-building
- Mocked integration tests for model responses
- Failure tests for timeout or unavailable model
- Regression tests ensuring deterministic output still works without AI

---

## Testing Standard For Every Stage

Each stage is complete only when it includes:

- unit tests for every new service or module
- happy-path and failure-path coverage
- edge-case coverage for thresholds and missing data
- system or integration tests for the full stage flow
- documentation updates for behavior changes

---

## Recommended Delivery Order

1. Stage 2: Metrics Engine
2. Stage 3: Recommendation Engine
3. Stage 4: Application Service Layer
4. Stage 5: Dashboard/UI
5. Stage 6: Persistence
6. Stage 7: Personalization
7. Stage 8: AI/LLM Layer

---

## Review Gates

Review after each stage for:

- data contracts
- rule correctness
- test completeness
- service boundaries
- threshold quality before advancing
