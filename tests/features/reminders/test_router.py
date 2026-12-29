import pytest
from fastapi.testclient import TestClient

from src.app import create_app


def test_create_and_list_reminders() -> None:
    payload = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00Z",
        "reminderHoursBefore": 24,
    }
    with TestClient(create_app()) as client:
        create_response = client.post("/reminders", json=payload)
        assert create_response.status_code == 201
        created = create_response.json()
        assert isinstance(created["id"], str)
        assert len(created["id"]) > 0
        assert created["customerName"] == "Maria Silva"
        assert created["email"] == "maria@email.com"
        assert created["appointmentDate"] == "2025-03-01T14:00:00Z"
        assert created["reminderHoursBefore"] == 24.0
        assert created["scheduledSendAt"] == "2025-02-28T14:00:00Z"
        assert created["status"] == "PENDING"

        list_response = client.get("/reminders")
        assert list_response.status_code == 200
        assert list_response.json() == [created]


def test_create_reminder_accepts_float_hours() -> None:
    payload = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00Z",
        "reminderHoursBefore": 23.5,
    }
    with TestClient(create_app()) as client:
        response = client.post("/reminders", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["reminderHoursBefore"] == 23.5
        assert data["scheduledSendAt"] == "2025-02-28T14:30:00Z"
        assert data["status"] == "PENDING"


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {},
        {
            "customerName": "Maria Silva",
            "email": "not-an-email",
            "appointmentDate": "2025-03-01T14:00:00Z",
            "reminderHoursBefore": 24,
        },
        {
            "customerName": "   ",
            "email": "maria@email.com",
            "appointmentDate": "2025-03-01T14:00:00Z",
            "reminderHoursBefore": 24,
        },
        {
            "customerName": "Maria Silva",
            "email": "maria@email.com",
            "appointmentDate": "2025-03-01T14:00:00Z",
            "reminderHoursBefore": 0,
        },
        {
            "customerName": "Maria Silva",
            "email": "maria@email.com",
            "appointmentDate": "2025-03-01T14:00:00Z",
            "reminderHoursBefore": -5,
        },
        {
            "customerName": "Maria Silva",
            "email": "maria@email.com",
            "appointmentDate": "invalid-date",
            "reminderHoursBefore": 24,
        },
    ],
)
def test_create_reminder_validation_errors(invalid_payload: dict[str, object]) -> None:
    with TestClient(create_app()) as client:
        response = client.post("/reminders", json=invalid_payload)
        assert response.status_code == 422


def test_list_reminders_empty() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/reminders")
        assert response.status_code == 200
        assert response.json() == []


def test_create_multiple_reminders_returns_unique_ids() -> None:
    payload_one = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00Z",
        "reminderHoursBefore": 24,
    }
    payload_two = {
        "customerName": "João Souza",
        "email": "joao@email.com",
        "appointmentDate": "2025-03-02T10:00:00Z",
        "reminderHoursBefore": 12,
    }
    with TestClient(create_app()) as client:
        first = client.post("/reminders", json=payload_one)
        second = client.post("/reminders", json=payload_two)
        assert first.status_code == 201
        assert second.status_code == 201
        first_data = first.json()
        second_data = second.json()
        assert first_data["id"] != second_data["id"]

        listed = client.get("/reminders")
        assert listed.status_code == 200
        assert listed.json() == [first_data, second_data]


def test_create_reminder_strips_customer_name_whitespace() -> None:
    payload = {
        "customerName": "  Maria Silva  ",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00Z",
        "reminderHoursBefore": 24,
    }
    with TestClient(create_app()) as client:
        response = client.post("/reminders", json=payload)
        assert response.status_code == 201
        assert response.json()["customerName"] == "Maria Silva"


def test_create_reminder_normalizes_naive_and_offset_dates() -> None:
    naive_payload = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T14:00:00",
        "reminderHoursBefore": 24,
    }
    offset_payload = {
        "customerName": "Maria Silva",
        "email": "maria@email.com",
        "appointmentDate": "2025-03-01T16:00:00+02:00",
        "reminderHoursBefore": 24,
    }
    with TestClient(create_app()) as client:
        naive_resp = client.post("/reminders", json=naive_payload)
        offset_resp = client.post("/reminders", json=offset_payload)
        assert naive_resp.status_code == 201
        assert offset_resp.status_code == 201

        for data in (naive_resp.json(), offset_resp.json()):
            assert data["appointmentDate"] == "2025-03-01T14:00:00Z"
            assert data["scheduledSendAt"] == "2025-02-28T14:00:00Z"
