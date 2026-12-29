from typing import Protocol, runtime_checkable

from src.features.reminders.domain.models import Reminder, ReminderStatus


@runtime_checkable
class ReminderRepository(Protocol):
    def create(self, reminder: Reminder) -> Reminder: ...

    def list_all(self, status: ReminderStatus | None = None) -> list[Reminder]: ...
