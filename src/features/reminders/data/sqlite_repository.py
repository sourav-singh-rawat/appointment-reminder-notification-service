import sqlite3
from datetime import datetime

from src.core.db import DatabaseProvider
from src.features.reminders.domain import Reminder, ReminderRepository, ReminderStatus

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    email TEXT NOT NULL,
    appointment_date TEXT NOT NULL,
    reminder_hours_before REAL NOT NULL,
    scheduled_send_at TEXT NOT NULL,
    status TEXT NOT NULL
)
"""


class SQLiteReminderRepository(ReminderRepository):
    def __init__(self, db: DatabaseProvider[sqlite3.Connection]) -> None:
        self._db = db

    def _ensure_table(self, conn: sqlite3.Connection) -> None:
        conn.execute(_CREATE_TABLE_SQL)

    def create(self, reminder: Reminder) -> Reminder:
        with self._db.session() as conn:
            self._ensure_table(conn)
            conn.execute(
                """
                INSERT INTO reminders (
                    id, customer_name, email, appointment_date,
                    reminder_hours_before, scheduled_send_at, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    reminder.id,
                    reminder.customer_name,
                    reminder.email,
                    reminder.appointment_date.isoformat(),
                    reminder.reminder_hours_before,
                    reminder.scheduled_send_at.isoformat(),
                    reminder.status.value,
                ),
            )
        return reminder

    def list_all(self, status: ReminderStatus | None = None) -> list[Reminder]:
        with self._db.session() as conn:
            self._ensure_table(conn)
            if status is None:
                rows = conn.execute(
                    """
                    SELECT id, customer_name, email, appointment_date,
                           reminder_hours_before, scheduled_send_at, status
                    FROM reminders
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, customer_name, email, appointment_date,
                           reminder_hours_before, scheduled_send_at, status
                    FROM reminders
                    WHERE status = ?
                    """,
                    (status.value,),
                ).fetchall()
        return [
            Reminder(
                id=row["id"],
                customer_name=row["customer_name"],
                email=row["email"],
                appointment_date=datetime.fromisoformat(row["appointment_date"]),
                reminder_hours_before=row["reminder_hours_before"],
                scheduled_send_at=datetime.fromisoformat(row["scheduled_send_at"]),
                status=ReminderStatus(row["status"]),
            )
            for row in rows
        ]
