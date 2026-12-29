from datetime import datetime
from typing import Protocol, runtime_checkable

from src.features.reminders.domain.models import Reminder, ReminderStatus


@runtime_checkable
class ReminderRepository(Protocol):
    def create(self, reminder: Reminder) -> Reminder: ...

    def list_all(self, status: ReminderStatus | None = None) -> list[Reminder]: ...

    def claim_due(self, now: datetime) -> list[Reminder]: ...

    def mark_sent(self, reminder_id: str, sent_at: datetime) -> None: ...

    def mark_failed(self, reminder_id: str, error_message: str) -> None: ...
