from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator
from pydantic.alias_generators import to_camel

from src.features.reminders.domain import ReminderStatus

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ReminderCreate(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
    )

    customer_name: NonEmptyStr
    email: EmailStr
    appointment_date: datetime
    reminder_hours_before: float = Field(gt=0, allow_inf_nan=False)

    @field_validator("appointment_date")
    @classmethod
    def normalize_appointment_date(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class ReminderResponse(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
        from_attributes=True,
    )

    id: str
    customer_name: str
    email: EmailStr
    appointment_date: datetime
    reminder_hours_before: float
    scheduled_send_at: datetime
    status: ReminderStatus
