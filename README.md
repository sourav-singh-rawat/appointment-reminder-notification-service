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
  - `src/core/` — external I/O and infrastructure (e.g., `db/` with `domain/` protocol and `data/` SQLite implementation).
  - `src/shared/` — pure utilities (planned for `clock`, `id_generator`, etc.).
  - `src/features/` — self-contained feature modules (e.g., `reminders/`).

```text
.
├── main.py                     # Root ASGI entrypoint (`main:app`, `uv run server`)
├── src/
│   ├── app.py                  # FastAPI app factory (`create_app`) & `/health`
│   ├── core/
│   │   └── db/
│   │       ├── domain/         # Driver-agnostic `DatabaseProvider` protocol
│   │       └── data/           # `SQLiteDatabase` (`:memory:`) implementation
│   └── features/
│       └── reminders/          # Reminders router & Pydantic schemas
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

Creates a reminder (in-memory for now).

**Request Body:**

```json
{
  "customerName": "Maria Silva",
  "email": "maria@email.com",
  "appointmentDate": "2025-03-01T14:00:00",
  "reminderHoursBefore": 24
}
```

`reminderHoursBefore` accepts positive integers or floats (e.g., `1.5`).

**Response (`201 Created`):**

Returns the created reminder payload.

### `GET /reminders`

Returns the list of reminders (`list[Any]`).
