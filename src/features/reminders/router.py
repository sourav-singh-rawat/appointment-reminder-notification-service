import json
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import HTMLResponse

from src.features.reminders.dependencies import get_reminder_service
from src.features.reminders.domain import ReminderStatus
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
    status_filter: Annotated[ReminderStatus | None, Query(alias="status")] = None,
) -> list[ReminderResponse]:
    return [
        ReminderResponse.model_validate(item)
        for item in service.list_reminders(status=status_filter)
    ]


@router.post("/send-due", response_class=HTMLResponse)
def send_due_reminders(
    service: Annotated[ReminderService, Depends(get_reminder_service)],
) -> HTMLResponse:
    logs = service.send_due_reminders()
    entries = logs if logs else ["No due reminders to send."]
    statements = "\n".join(
        f"console.log({json.dumps(entry).replace('</', '<\\/')});"
        for entry in entries
    )
    html = f"<!DOCTYPE html><html><body><script>\n{statements}\n</script></body></html>"
    return HTMLResponse(content=html)
