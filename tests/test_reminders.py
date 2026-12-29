from fastapi.testclient import TestClient

from main import app
from src.features.reminders import router as reminders_router

client = TestClient(app)


def test_create_and_list_reminders() -> None:
    reminders_router._reminders.clear()

    payload = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00",
        "reminderHoursBefore": 24,
    }
    create_response = client.post("/reminders", json=payload)
    assert create_response.status_code == 201
    assert create_response.json() == {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00",
        "reminderHoursBefore": 24.0,
    }

    list_response = client.get("/reminders")
    assert list_response.status_code == 200
    assert list_response.json() == [create_response.json()]


def test_create_reminder_accepts_float_hours() -> None:
    reminders_router._reminders.clear()

    payload = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00",
        "reminderHoursBefore": 1.5,
    }
    response = client.post("/reminders", json=payload)
    assert response.status_code == 201
    assert response.json()["reminderHoursBefore"] == 1.5
