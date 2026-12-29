import sqlite3
from datetime import datetime

from src.core.db import DatabaseProvider
from src.features.reminders.domain import Reminder, ReminderRepository, ReminderStatus
from src.shared import normalize_utc

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    email TEXT NOT NULL,
    appointment_date TEXT NOT NULL,
    reminder_hours_before REAL NOT NULL,
    scheduled_send_at TEXT NOT NULL,
    status TEXT NOT NULL,
    sent_at TEXT,
    error_message TEXT
)
"""

_SELECT_COLUMNS = """
id, customer_name, email, appointment_date,
reminder_hours_before, scheduled_send_at, status,
sent_at, error_message
"""


def _row_to_reminder(row: sqlite3.Row) -> Reminder:
    return Reminder(
        id=row["id"],
        customer_name=row["customer_name"],
        email=row["email"],
        appointment_date=datetime.fromisoformat(row["appointment_date"]),
        reminder_hours_before=row["reminder_hours_before"],
        scheduled_send_at=datetime.fromisoformat(row["scheduled_send_at"]),
        status=ReminderStatus(row["status"]),
        sent_at=datetime.fromisoformat(row["sent_at"]) if row["sent_at"] else None,
        error_message=row["error_message"],
    )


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
                    reminder_hours_before, scheduled_send_at, status,
                    sent_at, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    reminder.id,
                    reminder.customer_name,
                    reminder.email,
                    reminder.appointment_date.isoformat(),
                    reminder.reminder_hours_before,
                    reminder.scheduled_send_at.isoformat(),
                    reminder.status.value,
                    reminder.sent_at.isoformat() if reminder.sent_at else None,
                    reminder.error_message,
                ),
            )
        return reminder

    def list_all(self, status: ReminderStatus | None = None) -> list[Reminder]:
        with self._db.session() as conn:
            self._ensure_table(conn)
            if status is None:
                rows = conn.execute(
                    f"SELECT {_SELECT_COLUMNS} FROM reminders"
                ).fetchall()
            else:
                rows = conn.execute(
                    f"SELECT {_SELECT_COLUMNS} FROM reminders WHERE status = ?",
                    (status.value,),
                ).fetchall()
        return [_row_to_reminder(row) for row in rows]

    def claim_due(self, now: datetime) -> list[Reminder]:
        now_utc = normalize_utc(now)
        with self._db.session() as conn:
            self._ensure_table(conn)
            rows = conn.execute(
                f"""
                SELECT {_SELECT_COLUMNS}
                FROM reminders
                WHERE status = ? AND scheduled_send_at <= ?
                """,
                (ReminderStatus.PENDING.value, now_utc.isoformat()),
            ).fetchall()
            if not rows:
                return []
            ids = [row["id"] for row in rows]
            placeholders = ", ".join("?" for _ in ids)
            conn.execute(
                f"UPDATE reminders SET status = ? WHERE id IN ({placeholders})",
                (ReminderStatus.PROCESSING.value, *ids),
            )
        return [
            Reminder(
                id=row["id"],
                customer_name=row["customer_name"],
                email=row["email"],
                appointment_date=datetime.fromisoformat(row["appointment_date"]),
                reminder_hours_before=row["reminder_hours_before"],
                scheduled_send_at=datetime.fromisoformat(row["scheduled_send_at"]),
                status=ReminderStatus.PROCESSING,
                sent_at=(
                    datetime.fromisoformat(row["sent_at"]) if row["sent_at"] else None
                ),
                error_message=row["error_message"],
            )
            for row in rows
        ]

    def mark_sent(self, reminder_id: str, sent_at: datetime) -> None:
        sent_at_utc = normalize_utc(sent_at)
        with self._db.session() as conn:
            self._ensure_table(conn)
            conn.execute(
                """
                UPDATE reminders
                SET status = ?, sent_at = ?, error_message = NULL
                WHERE id = ?
                """,
                (ReminderStatus.SENT.value, sent_at_utc.isoformat(), reminder_id),
            )

    def mark_failed(self, reminder_id: str, error_message: str) -> None:
        with self._db.session() as conn:
            self._ensure_table(conn)
            conn.execute(
                """
                UPDATE reminders
                SET status = ?, error_message = ?
                WHERE id = ?
                """,
                (ReminderStatus.FAILED.value, error_message, reminder_id),
            )
