from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ReminderStatus(StrEnum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


@dataclass(frozen=True, slots=True)
class Reminder:
    id: str
    customer_name: str
    email: str
    appointment_date: datetime
    reminder_hours_before: float
    scheduled_send_at: datetime
    status: ReminderStatus
