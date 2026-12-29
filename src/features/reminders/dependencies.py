import sqlite3
from typing import Annotated

from fastapi import Depends, Request

from src.core.db import DatabaseProvider
from src.features.reminders.data import SQLiteReminderRepository
from src.features.reminders.domain import ReminderRepository
from src.features.reminders.service import ReminderService


def get_db(request: Request) -> DatabaseProvider[sqlite3.Connection]:
    return request.app.state.db


def get_reminder_repository(
    db: Annotated[DatabaseProvider[sqlite3.Connection], Depends(get_db)],
) -> ReminderRepository:
    return SQLiteReminderRepository(db)


def get_reminder_service(
    repository: Annotated[ReminderRepository, Depends(get_reminder_repository)],
) -> ReminderService:
    return ReminderService(repository)
