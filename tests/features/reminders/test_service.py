from datetime import datetime, timedelta, timezone

from src.features.reminders.domain import Reminder, ReminderRepository, ReminderStatus
from src.features.reminders.schemas import ReminderCreate
from src.features.reminders.service import ReminderService, calculate_scheduled_send_at


class FakeReminderRepository(ReminderRepository):
    def __init__(self) -> None:
        self.items: list[Reminder] = []

    def create(self, reminder: Reminder) -> Reminder:
        self.items.append(reminder)
        return reminder

    def list_all(self) -> list[Reminder]:
        return list(self.items)


def test_calculate_scheduled_send_at_integer_and_float() -> None:
    appointment = datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc)
    assert calculate_scheduled_send_at(appointment, 24) == datetime(
        2025, 2, 28, 14, 0, 0, tzinfo=timezone.utc
    )
    assert calculate_scheduled_send_at(appointment, 23.5) == datetime(
        2025, 2, 28, 14, 30, 0, tzinfo=timezone.utc
    )


def test_calculate_scheduled_send_at_normalizes_naive_and_offset() -> None:
    naive = datetime(2025, 3, 1, 14, 0, 0)
    assert calculate_scheduled_send_at(naive, 1) == datetime(
        2025, 3, 1, 13, 0, 0, tzinfo=timezone.utc
    )

    plus_two = datetime(2025, 3, 1, 16, 0, 0, tzinfo=timezone(timedelta(hours=2)))
    assert calculate_scheduled_send_at(plus_two, 2) == datetime(
        2025, 3, 1, 12, 0, 0, tzinfo=timezone.utc
    )


def test_service_creates_pending_reminder_with_generated_id() -> None:
    repo = FakeReminderRepository()
    service = ReminderService(repository=repo, id_generator=lambda: "rem-123")
    payload = ReminderCreate(
        customer_name="Maria Silva",
        email="maria@email.com",
        appointment_date=datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc),
        reminder_hours_before=23.5,
    )

    created = service.create_reminder(payload)
    assert created.id == "rem-123"
    assert created.status == ReminderStatus.PENDING
    assert created.scheduled_send_at == datetime(
        2025, 2, 28, 14, 30, 0, tzinfo=timezone.utc
    )
    assert service.list_reminders() == [created]


def test_calculate_scheduled_send_at_fractional_hours_no_microsecond_drift() -> None:
    appointment = datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc)

    quarter = calculate_scheduled_send_at(appointment, 0.25)
    assert quarter == datetime(2025, 3, 1, 13, 45, 0, tzinfo=timezone.utc)
    assert quarter.microsecond == 0

    third = calculate_scheduled_send_at(appointment, 1 / 3)
    assert third == datetime(2025, 3, 1, 13, 40, 0, tzinfo=timezone.utc)
    assert third.microsecond == 0


def test_service_list_reminders_empty() -> None:
    service = ReminderService(repository=FakeReminderRepository())
    assert service.list_reminders() == []


def test_service_default_id_generator_produces_unique_ids() -> None:
    service = ReminderService(repository=FakeReminderRepository())
    payload = ReminderCreate(
        customer_name="Maria Silva",
        email="maria@email.com",
        appointment_date=datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc),
        reminder_hours_before=24,
    )

    first = service.create_reminder(payload)
    second = service.create_reminder(payload)
    assert first.id
    assert second.id
    assert first.id != second.id
    assert len(service.list_reminders()) == 2
