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

## Endpoints

### `GET /health`

Returns server health status.

**Response (`200 OK`):**

```json
{
  "status": "ok"
}
```
