from typing import Annotated

from fastapi import APIRouter, Depends, status

from src.features.reminders.dependencies import get_reminder_service
from src.features.reminders.schemas import ReminderCreate, ReminderResponse
from src.features.reminders.service import ReminderService

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ReminderResponse)
def create_reminder(
    payload: ReminderCreate,
    service: Annotated[ReminderService, Depends(get_reminder_service)],
) -> ReminderResponse:
    reminder = service.create_reminder(payload)
    return ReminderResponse.model_validate(reminder)


@router.get("", response_model=list[ReminderResponse])
def list_reminders(
    service: Annotated[ReminderService, Depends(get_reminder_service)],
) -> list[ReminderResponse]:
    return [ReminderResponse.model_validate(item) for item in service.list_reminders()]
