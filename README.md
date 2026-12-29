# Appointment Reminder Notification Service

A lightweight FastAPI backend for scheduling, querying, and dispatching appointment reminders—built with Pragmatic Clean Architecture, strict Pydantic v2 validation, dependency inversion via `typing.Protocol`, and an atomic in-memory SQLite state machine.

## Tech Stack

- **Language:** Python 3.12+ (`requires-python = ">=3.12"`)
- **Web Framework & Server:** FastAPI (`>=0.115.0`) + Uvicorn (`>=0.32.0`)
- **Validation & Schemas:** Pydantic v2 + `email-validator` (`>=2.2.0`)
- **Database:** SQLite (`:memory:` via Python stdlib `sqlite3`)
- **Package Manager & Build:** `uv` + `hatchling`
- **Testing:** `pytest` (`>=8.0.0`) + FastAPI `TestClient` (`httpx>=0.27.0`)

## How to Run & Test

```bash
# Install dependencies and the `server` entrypoint
uv sync

# Start local dev server (http://127.0.0.1:8000 with hot reload)
uv run server

# Run test suite (42 tests)
uv run pytest
```

Interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs` while the server is running.

## API Documentation

| Method | Path | Description | Success Status |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Server health check | `200 OK` |
| `POST` | `/reminders` | Validate, compute `scheduledSendAt`, and store a reminder (`PENDING`) | `201 Created` |
| `GET` | `/reminders` | List reminders, optionally filtered by `?status=` | `200 OK` |
| `POST` | `/reminders/send-due` | Claim and dispatch due `PENDING` reminders (`scheduledSendAt <= now`) | `200 OK` |

### `GET /health`

```bash
curl http://127.0.0.1:8000/health
```

```json
{"status": "ok"}
```

### `POST /reminders`

Validates non-blank `customerName` (trimmed), RFC email (`EmailStr`), valid ISO 8601 `appointmentDate` (naive inputs normalized to UTC), and finite `reminderHoursBefore > 0` (supports floats like `23.5` for 23h 30m).

```bash
curl -X POST http://127.0.0.1:8000/reminders \
  -H "Content-Type: application/json" \
  -d '{
    "customerName": "Maria Silva",
    "email": "maria@email.com",
    "appointmentDate": "2025-03-01T14:00:00Z",
    "reminderHoursBefore": 23.5
  }'
```

**Response (`201 Created`):**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "customerName": "Maria Silva",
  "email": "maria@email.com",
  "appointmentDate": "2025-03-01T14:00:00Z",
  "reminderHoursBefore": 23.5,
  "scheduledSendAt": "2025-02-28T14:30:00Z",
  "status": "PENDING",
  "sentAt": null,
  "errorMessage": null
}
```

### `GET /reminders`

Optional query parameter: `status` (`PENDING` | `PROCESSING` | `SENT` | `FAILED`). Invalid values return `422 Unprocessable Entity`.

```bash
curl "http://127.0.0.1:8000/reminders"
curl "http://127.0.0.1:8000/reminders?status=PENDING"
```

**Response (`200 OK`):** JSON array of `ReminderResponse` objects.

### `POST /reminders/send-due`

Fetches UTC `now`, atomically claims all reminders where `status == "PENDING"` and `scheduledSendAt <= now` (`PENDING` → `PROCESSING`), dispatches each via `ConsoleNotificationProvider` (printing to server stdout), and marks each `SENT` (`sentAt = now`) or `FAILED` (`errorMessage`).

```bash
curl -X POST http://127.0.0.1:8000/reminders/send-due
```

**Response (`200 OK`):** JSON array of formatted strings from `ConsoleNotificationProvider` (`[]` when no due reminders are sent).

```json
[
  "Sending email to Maria Silva (maria@email.com): \"Hello Maria Silva! You have an appointment at 2025-03-01 14:00 UTC.\""
]
```

## Architecture, Patterns & Folder Structure

- **Pragmatic Clean Architecture (Feature-Based):** Business logic lives inside self-contained feature slices (`src/features/reminders/`) with clear `domain/` (entities + repository protocol), `data/` (SQLite adapter), `service.py`, `dependencies.py`, `schemas.py`, and `router.py` boundaries.
- **`core/` vs. `shared/` Split:** `src/core/` holds external I/O services (`db/`, `notifications/`); `src/shared/` holds pure, framework-free utilities (`clock.py`, `id_generator.py`).
- **Dependency Inversion & DI:** `DatabaseProvider[TSession]`, `NotificationProvider`, and `ReminderRepository` are `@runtime_checkable` `typing.Protocol` interfaces wired through FastAPI `Depends` and `app.state.db` (`lifespan`).
- **Reminder State Machine:**
  - `PENDING` → `PROCESSING` (atomic single-transaction `claim_due` prevents duplicate sends on concurrent triggers)
  - `PROCESSING` → `SENT` (`sentAt = now`) on delivery success
  - `PROCESSING` → `FAILED` (`errorMessage` recorded) on unsuccessful result or provider exception

```text
.
├── main.py                                   # Root ASGI entrypoint (`main:app`, `uv run server`)
├── pyproject.toml                            # Project metadata, dependencies, `server` script
├── src/
│   ├── app.py                                # FastAPI factory (`create_app`), DB lifespan & `/health`
│   ├── core/                                 # External I/O & infrastructure contracts/adapters
│   │   ├── db/
│   │   │   ├── domain/interface.py           # Driver-agnostic `DatabaseProvider[TSession]` protocol
│   │   │   └── data/sqlite.py                # `SQLiteDatabase` (`:memory:` default, commit/rollback)
│   │   └── notifications/
│   │       ├── domain/                       # `NotificationProvider` protocol & message/result models
│   │       └── data/console.py               # `ConsoleNotificationProvider` (stdout dev adapter)
│   ├── shared/                               # Pure, framework-free utilities
│   │   ├── clock.py                          # `utc_now()` & `normalize_utc()`
│   │   └── id_generator.py                   # `generate_id()` (`uuid4`)
│   └── features/
│       └── reminders/                        # Self-contained reminders feature slice
│           ├── domain/                       # `Reminder`, `ReminderStatus`, `ReminderRepository`
│           ├── data/sqlite_repository.py     # `SQLiteReminderRepository` (atomic `claim_due`)
│           ├── schemas.py                    # Pydantic v2 camelCase/snake_case boundary models
│           ├── service.py                    # `ReminderService` & `scheduledSendAt` calculation
│           ├── dependencies.py               # FastAPI `Depends` wiring (DB → repo → service)
│           └── router.py                     # `/reminders` & `/reminders/send-due` routes
└── tests/                                    # Mirrors `src/` (`core/`, `features/`, `shared/`, `test_health.py`)
```

## Key Decisions & Trade-offs

- **SQLite `:memory:` via `DatabaseProvider`:** Zero external setup and real SQL transactions (`commit`/`rollback`) out of the box, at the cost of ephemeral data across restarts (swappable via `db_path` or a new `data/` adapter).
- **Pydantic v2 Boundary Models:** Python internals stay PEP 8 `snake_case` while JSON uses `camelCase` via `alias_generator=to_camel`; built-in `EmailStr` and `StringConstraints` eliminate custom validation boilerplate.
- **UTC Normalization & Integer-Second Float Offset:** All timestamps normalize to UTC (`normalize_utc`), and float `reminderHoursBefore` converts via `timedelta(seconds=round(hours * 3600))` to avoid binary float microsecond drift (e.g., `23.5` → exact 23h 30m).
- **`typing.Protocol` Interfaces + FastAPI `Depends`:** Enables zero-boilerplate structural typing and fast unit tests with fakes (`FakeReminderRepository`, `FakeNotificationProvider`) without coupling domain/service code to SQLite or HTTP.
- **Atomic `PENDING → PROCESSING` Claim:** Prevents duplicate sends across concurrent `/send-due` calls; a crash mid-send leaves rows in `PROCESSING` until a production sweeper reclaims them.

## Production Readiness, Future Scope & Scalability

The protocol-driven layout makes scaling individual layers straightforward without rewriting business logic:

- **Database Scaling (`DatabaseProvider` + `ReminderRepository`):** Swap SQLite for PostgreSQL (with a partial index `WHERE status = 'PENDING'` on `scheduled_send_at` and `SELECT ... FOR UPDATE SKIP LOCKED` for horizontal workers) or MongoDB (`findOneAndUpdate`) by adding adapters in `src/core/db/data/` and `src/features/reminders/data/`, plus Alembic migrations.
- **Automated Dispatch & Worker Autoscaling:** Replace manual `POST /reminders/send-due` triggers with a cron poller pushing due IDs onto a message queue (SQS, BullMQ, or RabbitMQ) consumed by autoscaled workers invoking `ReminderService` directly.
- **Reliability, Retries & Recovery:** Add exponential backoff retries + Dead Letter Queue (DLQ) for transient `FAILED` sends, and a timeout sweeper to reclaim stale `PROCESSING` rows after worker crashes.
- **Multi-Channel Notifications (`NotificationProvider`):** Add SendGrid, AWS SES, Twilio SMS, or WhatsApp providers under `src/core/notifications/data/` and swap/compose them in `dependencies.py`.
- **i18n & Per-User Timezones:** Store recipient locale/IANA timezone on reminders to render localized notification bodies in local time while keeping scheduling in UTC.
- **Core Amenities & Feature Growth:** Add `src/core/{config,logger,errors}` (env settings, structured JSON logs, OpenTelemetry metrics/tracing, centralized error handlers), auth/rate limiting, new `src/features/<name>/` slices, and containerized multi-worker deployment (Uvicorn/Gunicorn).

## Screenshots

### 1. Server Console Output (Terminal)

![Server Console Output](screenshots/00-console.png)

### 2. Swagger `/docs` — `POST /reminders`

![POST /reminders in Swagger UI](screenshots/01-post-reminder.png)

### 3. Swagger `/docs` — `GET /reminders`

![GET /reminders in Swagger UI](screenshots/02-get-reminders.png)

### 4. Swagger `/docs` — `POST /reminders/send-due`

![POST /reminders/send-due in Swagger UI](screenshots/03-post-send-due.png)

## Out of Scope (MVP Boundaries)

Intentionally excluded for this MVP:
- Real SMTP, SendGrid, SES, SMS, or WhatsApp delivery
- Authentication, authorization, or API key management
- Frontend UI
- Persistent external database servers, schema migrations, or cloud infrastructure/CI-CD
