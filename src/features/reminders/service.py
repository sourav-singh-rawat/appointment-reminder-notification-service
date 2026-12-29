from collections.abc import Callable
from datetime import datetime, timedelta

from src.core.notifications import (
    ConsoleNotificationProvider,
    NotificationMessage,
    NotificationProvider,
)
from src.features.reminders.domain import Reminder, ReminderRepository, ReminderStatus
from src.features.reminders.schemas import ReminderCreate
from src.shared import generate_id, normalize_utc, utc_now


def calculate_scheduled_send_at(
    appointment_date: datetime,
    reminder_hours_before: float,
) -> datetime:
    return normalize_utc(appointment_date) - timedelta(
        seconds=round(reminder_hours_before * 3600)
    )


class ReminderService:
    def __init__(
        self,
        repository: ReminderRepository,
        notification_provider: NotificationProvider | None = None,
        id_generator: Callable[[], str] = generate_id,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._notification_provider = (
            notification_provider
            if notification_provider is not None
            else ConsoleNotificationProvider()
        )
        self._id_generator = id_generator
        self._clock = clock

    def create_reminder(self, payload: ReminderCreate) -> Reminder:
        scheduled_send_at = calculate_scheduled_send_at(
            payload.appointment_date,
            payload.reminder_hours_before,
        )
        reminder = Reminder(
            id=self._id_generator(),
            customer_name=payload.customer_name,
            email=payload.email,
            appointment_date=payload.appointment_date,
            reminder_hours_before=payload.reminder_hours_before,
            scheduled_send_at=scheduled_send_at,
            status=ReminderStatus.PENDING,
        )
        return self._repository.create(reminder)

    def list_reminders(self, status: ReminderStatus | None = None) -> list[Reminder]:
        return self._repository.list_all(status=status)

    def send_due_reminders(self) -> list[str]:
        now = self._clock()
        claimed = self._repository.claim_due(now)
        logs: list[str] = []
        for reminder in claimed:
            formatted_date = reminder.appointment_date.strftime("%Y-%m-%d %H:%M UTC")
            message = NotificationMessage(
                recipient=reminder.email,
                recipient_name=reminder.customer_name,
                body=(
                    f"Hello {reminder.customer_name}! "
                    f"You have an appointment at {formatted_date}."
                ),
            )
            try:
                result = self._notification_provider.send(message)
            except Exception as exc:
                self._repository.mark_failed(reminder.id, str(exc))
                continue

            if result.success:
                self._repository.mark_sent(reminder.id, now)
                logs.append(result.detail or message.body)
            else:
                self._repository.mark_failed(
                    reminder.id,
                    result.detail or "Notification failed",
                )
        return logs
