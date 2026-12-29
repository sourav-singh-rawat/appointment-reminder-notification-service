import sqlite3
from collections.abc import Generator
from contextlib import contextmanager

from src.core.db.domain import DatabaseProvider


class SQLiteDatabase(DatabaseProvider[sqlite3.Connection]):
    def __init__(self, db_path: str = ":memory:") -> None:
        self._db_path = db_path
        self._connection: sqlite3.Connection | None = None

    def connect(self) -> None:
        if self._connection is None:
            conn = sqlite3.connect(self._db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            self._connection = conn

    def disconnect(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def ping(self) -> bool:
        if self._connection is None:
            return False
        try:
            self._connection.execute("SELECT 1")
            return True
        except sqlite3.Error:
            return False

    @contextmanager
    def session(self) -> Generator[sqlite3.Connection, None, None]:
        if self._connection is None:
            raise RuntimeError("Database is not connected")
        try:
            yield self._connection
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
