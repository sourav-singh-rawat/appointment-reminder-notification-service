# Appointment Notification API

## Setup

```bash
uv sync
```

## Run Server

```bash
uv run server
```

## Run Tests

```bash
uv run pytest
```

## Database

This project uses SQLite with an in-memory (`:memory:`) database via `SQLiteDatabase` (`src/core/db/data/sqlite.py`).

## Endpoints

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
