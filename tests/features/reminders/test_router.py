from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.core.db import SQLiteDatabase
from src.features.reminders.data import SQLiteReminderRepository
from src.features.reminders.domain import Reminder, ReminderStatus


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


def test_list_reminders_filter_by_status() -> None:
    db = SQLiteDatabase()
    with TestClient(create_app(db=db)) as client:
        pending_resp = client.post(
            "/reminders",
            json={
                "customerName": "Pending User",
                "email": "pending@email.com",
                "appointmentDate": "2025-03-01T14:00:00Z",
                "reminderHoursBefore": 24,
            },
        )
        assert pending_resp.status_code == 201
        pending_id = pending_resp.json()["id"]

        repo = SQLiteReminderRepository(db)
        appointment = datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc)
        scheduled = datetime(2025, 2, 28, 14, 0, 0, tzinfo=timezone.utc)
        repo.create(
            Reminder(
                id="rem-sent",
                customer_name="Sent User",
                email="sent@email.com",
                appointment_date=appointment,
                reminder_hours_before=24.0,
                scheduled_send_at=scheduled,
                status=ReminderStatus.SENT,
            )
        )
        repo.create(
            Reminder(
                id="rem-failed",
                customer_name="Failed User",
                email="failed@email.com",
                appointment_date=appointment,
                reminder_hours_before=24.0,
                scheduled_send_at=scheduled,
                status=ReminderStatus.FAILED,
            )
        )

        all_resp = client.get("/reminders")
        assert all_resp.status_code == 200
        assert len(all_resp.json()) == 3

        pending_list = client.get("/reminders?status=PENDING")
        assert pending_list.status_code == 200
        assert [item["id"] for item in pending_list.json()] == [pending_id]

        sent_list = client.get("/reminders?status=SENT")
        assert sent_list.status_code == 200
        assert [item["id"] for item in sent_list.json()] == ["rem-sent"]

        failed_list = client.get("/reminders?status=FAILED")
        assert failed_list.status_code == 200
        assert [item["id"] for item in failed_list.json()] == ["rem-failed"]


def test_list_reminders_filter_no_matches() -> None:
    with TestClient(create_app()) as client:
        create_resp = client.post(
            "/reminders",
            json={
                "customerName": "Maria Silva",
                "email": "maria@email.com",
                "appointmentDate": "2025-03-01T14:00:00Z",
                "reminderHoursBefore": 24,
            },
        )
        assert create_resp.status_code == 201

        sent_list = client.get("/reminders?status=SENT")
        assert sent_list.status_code == 200
        assert sent_list.json() == []


def test_list_reminders_invalid_status_returns_422() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/reminders?status=INVALID")
        assert response.status_code == 422


def test_send_due_reminders_returns_json_logs_and_updates_status(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with TestClient(create_app()) as client:
        due_resp = client.post(
            "/reminders",
            json={
                "customerName": "Maria Silva",
                "email": "maria@email.com",
                "appointmentDate": "2020-01-02T14:00:00Z",
                "reminderHoursBefore": 24,
            },
        )
        assert due_resp.status_code == 201
        due_id = due_resp.json()["id"]

        future_resp = client.post(
            "/reminders",
            json={
                "customerName": "Future User",
                "email": "future@email.com",
                "appointmentDate": "2099-01-02T14:00:00Z",
                "reminderHoursBefore": 24,
            },
        )
        assert future_resp.status_code == 201
        future_id = future_resp.json()["id"]

        expected_log = (
            'Sending email to Maria Silva (maria@email.com): '
            '"Hello Maria Silva! You have an appointment at 2020-01-02 14:00 UTC."'
        )
        send_resp = client.post("/reminders/send-due")
        assert send_resp.status_code == 200
        assert send_resp.json() == [expected_log]
        assert expected_log in capsys.readouterr().out

        sent_list = client.get("/reminders?status=SENT")
        assert sent_list.status_code == 200
        sent_items = sent_list.json()
        assert len(sent_items) == 1
        assert sent_items[0]["id"] == due_id
        assert sent_items[0]["sentAt"] is not None
        assert sent_items[0]["errorMessage"] is None

        pending_list = client.get("/reminders?status=PENDING")
        assert pending_list.status_code == 200
        assert [item["id"] for item in pending_list.json()] == [future_id]

        second_send = client.post("/reminders/send-due")
        assert second_send.status_code == 200
        assert second_send.json() == []
