from typing import Any

from fastapi import APIRouter, status

from src.features.reminders.schemas import ReminderCreate

router = APIRouter(prefix="/reminders", tags=["reminders"])

_reminders: list[Any] = []


@router.post("", status_code=status.HTTP_201_CREATED)
def create_reminder(payload: ReminderCreate) -> dict[str, Any]:
    item = payload.model_dump(mode="json", by_alias=True)
    _reminders.append(item)
    return item


@router.get("", response_model=list[Any])
def list_reminders() -> list[Any]:
    return _reminders
