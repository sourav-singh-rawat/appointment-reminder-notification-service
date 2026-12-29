from dataclasses import replace
from datetime import datetime, timedelta, timezone

from src.core.notifications import (
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
)
from src.features.reminders.domain import Reminder, ReminderRepository, ReminderStatus
from src.features.reminders.schemas import ReminderCreate
from src.features.reminders.service import ReminderService, calculate_scheduled_send_at


class FakeReminderRepository(ReminderRepository):
    def __init__(self) -> None:
        self.items: list[Reminder] = []

    def create(self, reminder: Reminder) -> Reminder:
        self.items.append(reminder)
        return reminder

    def list_all(self, status: ReminderStatus | None = None) -> list[Reminder]:
        if status is None:
            return list(self.items)
        return [item for item in self.items if item.status == status]

    def claim_due(self, now: datetime) -> list[Reminder]:
        claimed: list[Reminder] = []
        updated: list[Reminder] = []
        for item in self.items:
            if item.status == ReminderStatus.PENDING and item.scheduled_send_at <= now:
                processing = replace(item, status=ReminderStatus.PROCESSING)
                claimed.append(processing)
                updated.append(processing)
            else:
                updated.append(item)
        self.items = updated
        return claimed

    def mark_sent(self, reminder_id: str, sent_at: datetime) -> None:
        self.items = [
            replace(
                item,
                status=ReminderStatus.SENT,
                sent_at=sent_at,
                error_message=None,
            )
            if item.id == reminder_id
            else item
            for item in self.items
        ]

    def mark_failed(self, reminder_id: str, error_message: str) -> None:
        self.items = [
            replace(
                item,
                status=ReminderStatus.FAILED,
                error_message=error_message,
            )
            if item.id == reminder_id
            else item
            for item in self.items
        ]


class FakeNotificationProvider(NotificationProvider):
    def __init__(
        self,
        result: NotificationResult | None = None,
        error: Exception | None = None,
    ) -> None:
        self._result = result or NotificationResult(success=True, detail="sent ok")
        self._error = error
        self.sent_messages: list[NotificationMessage] = []

    def send(self, message: NotificationMessage) -> NotificationResult:
        self.sent_messages.append(message)
        if self._error is not None:
            raise self._error
        return self._result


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


def test_service_list_reminders_filters_by_status() -> None:
    repo = FakeReminderRepository()
    appointment = datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc)
    scheduled = datetime(2025, 2, 28, 14, 0, 0, tzinfo=timezone.utc)
    pending = Reminder(
        id="rem-pending",
        customer_name="Pending User",
        email="pending@email.com",
        appointment_date=appointment,
        reminder_hours_before=24.0,
        scheduled_send_at=scheduled,
        status=ReminderStatus.PENDING,
    )
    sent = Reminder(
        id="rem-sent",
        customer_name="Sent User",
        email="sent@email.com",
        appointment_date=appointment,
        reminder_hours_before=24.0,
        scheduled_send_at=scheduled,
        status=ReminderStatus.SENT,
    )
    failed = Reminder(
        id="rem-failed",
        customer_name="Failed User",
        email="failed@email.com",
        appointment_date=appointment,
        reminder_hours_before=24.0,
        scheduled_send_at=scheduled,
        status=ReminderStatus.FAILED,
    )
    repo.create(pending)
    repo.create(sent)
    repo.create(failed)

    service = ReminderService(repository=repo)
    assert service.list_reminders() == [pending, sent, failed]
    assert service.list_reminders(status=ReminderStatus.PENDING) == [pending]
    assert service.list_reminders(status=ReminderStatus.SENT) == [sent]
    assert service.list_reminders(status=ReminderStatus.FAILED) == [failed]


def test_send_due_reminders_transitions_to_sent_and_skips_future() -> None:
    now = datetime(2025, 2, 28, 14, 0, 0, tzinfo=timezone.utc)
    repo = FakeReminderRepository()
    provider = FakeNotificationProvider(
        result=NotificationResult(success=True, detail="delivered")
    )
    due = Reminder(
        id="rem-due",
        customer_name="Due User",
        email="due@email.com",
        appointment_date=datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc),
        reminder_hours_before=24.0,
        scheduled_send_at=now,
        status=ReminderStatus.PENDING,
    )
    future = Reminder(
        id="rem-future",
        customer_name="Future User",
        email="future@email.com",
        appointment_date=datetime(2025, 3, 5, 14, 0, 0, tzinfo=timezone.utc),
        reminder_hours_before=24.0,
        scheduled_send_at=datetime(2025, 3, 4, 14, 0, 0, tzinfo=timezone.utc),
        status=ReminderStatus.PENDING,
    )
    repo.create(due)
    repo.create(future)

    service = ReminderService(
        repository=repo,
        notification_provider=provider,
        clock=lambda: now,
    )

    logs = service.send_due_reminders()
    assert logs == ["delivered"]
    assert len(provider.sent_messages) == 1

    sent_items = repo.list_all(status=ReminderStatus.SENT)
    assert len(sent_items) == 1
    assert sent_items[0].id == "rem-due"
    assert sent_items[0].sent_at == now
    assert sent_items[0].error_message is None

    pending_items = repo.list_all(status=ReminderStatus.PENDING)
    assert [item.id for item in pending_items] == ["rem-future"]

    # Second run does not re-send already sent/claimed reminders
    assert service.send_due_reminders() == []
    assert len(provider.sent_messages) == 1


def test_send_due_reminders_marks_failed_on_unsuccessful_result() -> None:
    now = datetime(2025, 2, 28, 14, 0, 0, tzinfo=timezone.utc)
    repo = FakeReminderRepository()
    provider = FakeNotificationProvider(
        result=NotificationResult(success=False, detail="provider error")
    )
    repo.create(
        Reminder(
            id="rem-1",
            customer_name="Maria Silva",
            email="maria@email.com",
            appointment_date=datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc),
            reminder_hours_before=24.0,
            scheduled_send_at=now,
            status=ReminderStatus.PENDING,
        )
    )
    service = ReminderService(
        repository=repo,
        notification_provider=provider,
        clock=lambda: now,
    )

    logs = service.send_due_reminders()
    assert logs == []
    failed_items = repo.list_all(status=ReminderStatus.FAILED)
    assert len(failed_items) == 1
    assert failed_items[0].error_message == "provider error"
    assert failed_items[0].sent_at is None


def test_send_due_reminders_marks_failed_on_exception() -> None:
    now = datetime(2025, 2, 28, 14, 0, 0, tzinfo=timezone.utc)
    repo = FakeReminderRepository()
    provider = FakeNotificationProvider(error=RuntimeError("network down"))
    repo.create(
        Reminder(
            id="rem-1",
            customer_name="Maria Silva",
            email="maria@email.com",
            appointment_date=datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc),
            reminder_hours_before=24.0,
            scheduled_send_at=now,
            status=ReminderStatus.PENDING,
        )
    )
    service = ReminderService(
        repository=repo,
        notification_provider=provider,
        clock=lambda: now,
    )

    logs = service.send_due_reminders()
    assert logs == []
    failed_items = repo.list_all(status=ReminderStatus.FAILED)
    assert len(failed_items) == 1
    assert failed_items[0].error_message == "network down"
    assert failed_items[0].sent_at is None
