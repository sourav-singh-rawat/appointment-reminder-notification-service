from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from src.features.reminders.domain import Reminder, ReminderRepository, ReminderStatus
from src.features.reminders.schemas import ReminderCreate
from src.shared import generate_id


def calculate_scheduled_send_at(
    appointment_date: datetime,
    reminder_hours_before: float,
) -> datetime:
    utc_date = (
        appointment_date.replace(tzinfo=timezone.utc)
        if appointment_date.tzinfo is None
        else appointment_date.astimezone(timezone.utc)
    )
    return utc_date - timedelta(seconds=round(reminder_hours_before * 3600))


class ReminderService:
    def __init__(
        self,
        repository: ReminderRepository,
        id_generator: Callable[[], str] = generate_id,
    ) -> None:
        self._repository = repository
        self._id_generator = id_generator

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
