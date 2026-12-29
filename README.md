# Appointment Notification API

A lightweight FastAPI service for managing appointment reminders, structured with Pragmatic Clean Architecture.

## Tech Stack

- **Language:** Python 3.12+
- **Web Framework:** FastAPI + Uvicorn
- **Validation & Schemas:** Pydantic v2 (`snake_case` internals, `camelCase` JSON API boundary)
- **Database:** SQLite (`:memory:` via Python stdlib `sqlite3`)
- **Package Manager:** `uv`
- **Testing:** `pytest` + FastAPI `TestClient` (`httpx`)

## Architecture & Pattern

- **Pattern:** Pragmatic Clean Architecture, organized by feature.
- **Core / Shared Split:**
  - `src/core/` — external I/O and infrastructure (`db/`, `notifications/`).
  - `src/shared/` — pure utilities (`clock.py`, `id_generator.py`).
  - `src/features/` — self-contained feature modules (e.g., `reminders/`).

```text
.
├── main.py                     # Root ASGI entrypoint (`main:app`, `uv run server`)
├── src/
│   ├── app.py                  # FastAPI app factory (`create_app`), lifespan & `/health`
│   ├── core/
│   │   ├── db/
│   │   │   ├── domain/         # Driver-agnostic `DatabaseProvider` protocol
│   │   │   └── data/           # `SQLiteDatabase` (`:memory:`) implementation
│   │   └── notifications/
│   │       ├── domain/         # `NotificationProvider` protocol & message/result models
│   │       └── data/           # `ConsoleNotificationProvider` implementation
│   ├── shared/                 # Pure utilities (`clock.py`, `id_generator.py`)
│   └── features/
│       └── reminders/          # `domain/`, `data/`, `service.py`, `dependencies.py`, `schemas.py`, `router.py`
└── tests/                      # Mirrors `src/` (`core/`, `features/`, `test_health.py`)
```

## Getting Started

### Setup

```bash
uv sync
```

### Run Server

```bash
uv run server
```

### Run Tests

```bash
uv run pytest
```

## Database

This project uses SQLite with an in-memory (`:memory:`) database via `SQLiteDatabase` (`src/core/db/data/sqlite.py`), implementing the `DatabaseProvider` protocol (`src/core/db/domain/interface.py`).

## API Endpoints

### `GET /health`

Returns server health status.

**Response (`200 OK`):**

```json
{
  "status": "ok"
}
```

### `POST /reminders`

Validates and stores a reminder in SQLite with `status: "PENDING"` and computed `scheduledSendAt` (in UTC).

**Request Body:**

```json
{
  "customerName": "Maria Silva",
  "email": "maria@email.com",
  "appointmentDate": "2025-03-01T14:00:00Z",
  "reminderHoursBefore": 24
}
```

- `customerName` must be non-empty.
- `email` must be a valid email address.
- `appointmentDate` must be a valid ISO 8601 date (naive dates are treated as UTC).
- `reminderHoursBefore` must be `> 0` and accepts integers or floats (e.g., `23.5` for 23h 30m).

**Response (`201 Created`):**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "customerName": "Maria Silva",
  "email": "maria@email.com",
  "appointmentDate": "2025-03-01T14:00:00Z",
  "reminderHoursBefore": 24.0,
  "scheduledSendAt": "2025-02-28T14:00:00Z",
  "status": "PENDING",
  "sentAt": null,
  "errorMessage": null
}
```

`status` values: `PENDING` | `PROCESSING` | `SENT` | `FAILED`.

### `GET /reminders`

Returns stored reminders (`list[ReminderResponse]`), optionally filtered by status query parameter (`?status=PENDING`, `?status=PROCESSING`, `?status=SENT`, or `?status=FAILED`).

### `POST /reminders/send-due`

Claims all due reminders (`status == "PENDING"` and `scheduledSendAt <= now`) by atomically transitioning them to `PROCESSING`, sends each via `ConsoleNotificationProvider`, then transitions to `SENT` (with `sentAt`) or `FAILED` (with `errorMessage`).

**Response (`200 OK`, `text/html`):**

Returns an HTML page containing a `<script>` tag that executes `console.log(...)` for each sent notification (or `"No due reminders to send."`).
