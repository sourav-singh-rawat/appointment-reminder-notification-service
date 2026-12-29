from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ReminderCreate(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
    )

    customer_name: str = Field(min_length=1)
    email: str = Field(min_length=1)
    appointment_date: datetime
    reminder_hours_before: float = Field(gt=0)
