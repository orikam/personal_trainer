# Garmin AI Trainer – Stage 1 PRD

## 1. Overview

### Objective
Build a Python application that allows a user to:

> Upload Garmin data and receive a dashboard recommendation:
> - PUSH
> - GO EASY
> - REST

### Goal
Provide a deterministic training pipeline starting with data ingestion.

---

## 2. Scope

### Included (MVP)
- Upload Garmin data file (`.csv`, `.fit`)
- Save raw uploaded file
- Parse activities into structured objects
- Unit tests for each module
- System tests for full flow

### Excluded
- Garmin API integration
- AI/LLM recommendations
- Personalized learning
- Injury prediction models
- Metrics and recommendation engine (next stage)

---

## 3. User Flow

1. User uploads Garmin file
2. System saves raw file to disk
3. System parses file into `Activity` objects
4. (Next stage) Compute metrics
5. (Next stage) Generate recommendation
6. Dashboard displays result

---

## 4. Functional Requirements

### 4.1 File Upload
- Accept `.csv` and `.fit` files
- Reject unsupported formats
- Handle invalid or corrupted input gracefully

### 4.2 Storage

#### Behavior
- Save uploaded file under `data/uploads/`

#### Naming
- Format: `{timestamp}_{sanitized_filename}`
- Example: `20260329T123045Z_garmin_export.fit`

#### Requirements
- Create directory if it does not exist
- Sanitize filename by removing unsafe characters
- Return saved file path

### 4.3 Parser (High-Level)

#### Input
- Binary file-like object plus filename

#### Output
- `list[Activity]`

#### Dispatcher (MANDATORY)

```python
if filename.endswith(".csv"):
    return parse_csv(...)
elif filename.endswith(".fit"):
    return parse_fit(...)
else:
    raise ParserError
```

### 4.4 Activity Model

```python
Activity:
  date: datetime
  distance_km: float
  duration_min: float
  avg_hr: Optional[int]
  training_load: Optional[float]
```

### 4.5 CSV Parsing

#### Required columns
- `date`
- `distance_km`
- `duration_min`

#### Optional columns
- `avg_hr`
- `training_load`

#### Validation Rules

| Field | Rule |
|---|---|
| `date` | valid ISO format |
| `distance_km` | `>= 0` |
| `duration_min` | `> 0` |
| `avg_hr` | `> 0` if present |
| `training_load` | `>= 0` if present |

#### Behavior
- Empty optional fields must map to `None`
- Missing required columns must raise an error
- Invalid values must raise an error

### 4.6 FIT Parsing (CRITICAL)

#### Library
Use:

```python
from fitparse import FitFile
```

#### Core Rule
Only use **session** messages.

Do **not** use:
- `record`
- `lap`
- `event`

#### Why
- `session` contains the aggregated activity summary needed for Stage 1
- A FIT file usually has one session, but may contain multiple sessions

#### Step-by-Step Implementation

##### Step 1: Load file

```python
fitfile = FitFile(file_obj)
```

##### Step 2: Get sessions

```python
sessions = fitfile.get_messages("session")
```

##### Step 3: Extract fields

```python
data = {}
for field in session:
    data[field.name] = field.value
```

#### Field Mapping (MANDATORY)

| Activity Field | FIT Field |
|---|---|
| `date` | `start_time` or `timestamp` |
| `distance_km` | `total_distance / 1000` |
| `duration_min` | `total_timer_time / 60` |
| `avg_hr` | `avg_heart_rate` |
| `training_load` | `total_training_effect` or `None` |

#### Implementation Rules

##### Date

```python
date = data.get("start_time") or data.get("timestamp")
```

##### Distance

```python
distance_km = data.get("total_distance", 0) / 1000
```

##### Duration

```python
duration_min = data.get("total_timer_time", 0) / 60
```

##### Heart Rate

```python
avg_hr = data.get("avg_heart_rate")
```

##### Training Load

```python
training_load = data.get("total_training_effect")
```

#### Validation
Reject a session if:
- `date` is `None`
- `duration_min == 0`

#### Multi-session Handling
- If multiple sessions exist, return multiple `Activity` objects

#### Error Handling

```python
try:
    ...
except Exception:
    raise ParserError("Corrupted FIT file")
```

---

## 5. Error Handling (Global)

System must raise clear errors for:
- Unsupported file type
- Missing required columns
- Invalid values
- Corrupted FIT file
- Empty dataset

---

## 6. Project Structure (MANDATORY)

```text
project_root/
│
├── app/
│   ├── main.py                # future Streamlit entrypoint
│   │
│   ├── models/
│   │   └── activity.py        # Activity dataclass (data only)
│   │
│   ├── services/
│   │   ├── parser.py          # CSV + FIT parsing logic
│   │   └── storage.py         # File saving logic
│   │
│   └── utils/                 # optional, future use
│
├── tests/
│   ├── unit/
│   │   ├── test_parser.py
│   │   ├── test_storage.py
│   │
│   └── system/
│       └── test_full_flow.py
│
├── data/
│   └── uploads/               # Saved raw uploaded files
│
├── requirements.txt
└── README.md
```

---

## 7. Structure Rules (CRITICAL)

- `models/` contains data only and no business logic
- `services/` contains business logic only
- `tests/unit/` contains isolated logic tests
- `tests/system/` contains end-to-end or full-flow tests
- `data/uploads/` contains runtime artifacts only

### Strict Constraints
- No parsing logic in UI
- No storage logic inside parser
- No side effects in models
- Services must be independently testable

---

## 8. Testing Requirements (MANDATORY)

### 8.1 Unit Tests

#### Parser (CSV)
- Valid CSV parsing
- Missing columns
- Invalid values
- Empty file

#### Parser (FIT)
- Valid FIT parsing
- Multiple sessions
- Missing optional fields
- Corrupted FIT file

#### Storage
- File saved correctly
- Filename sanitized
- Directory created automatically
- Content preserved

### 8.2 System Tests

#### Full Flow
Simulate:
1. Upload CSV
2. Upload FIT
3. Save file
4. Parse file

Validate:
- File exists
- Activities parsed correctly
- No crashes

---

## 9. Definition of Done

- CSV parser implemented
- FIT parser implemented
- Storage implemented
- Unit tests pass
- System tests pass
- Code is modular and readable

---

## 10. Constraints

- No database in Stage 1; parsed data remains in memory
- No UI logic inside services
- Keep parsing logic isolated per format

---

## 11. Dependencies

```txt
fitparse>=1.2.0
pytest>=8.0.0
```

---

## 12. Notes for Codex (CRITICAL)

- Do not guess FIT field names
- Do not parse `record` messages
- Do not compute averages manually from raw FIT records
- Always use session summary
- Always convert units:
  - meters to km
  - seconds to minutes
- Missing optional fields must become `None`
- Keep CSV and FIT parsing separate

---

## 13. Acceptance Criteria

- Valid CSV returns `Activity` objects
- Valid FIT returns `Activity` objects
- Multiple sessions are supported
- Units are correctly converted
- Invalid input raises clear errors
- Files are saved correctly
- All tests pass
