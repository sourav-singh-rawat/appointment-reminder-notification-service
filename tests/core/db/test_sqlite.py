from pathlib import Path

import pytest

from src.core.db import DatabaseProvider, SQLiteDatabase


def test_sqlite_implements_database_protocol() -> None:
    db = SQLiteDatabase()
    assert isinstance(db, DatabaseProvider)


def test_sqlite_connect_ping_disconnect() -> None:
    db = SQLiteDatabase()
    assert db.ping() is False

    db.connect()
    assert db.ping() is True

    db.disconnect()
    assert db.ping() is False


def test_sqlite_session_commits_on_success() -> None:
    db = SQLiteDatabase()
    db.connect()
    try:
        with db.session() as conn:
            conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
            conn.execute("INSERT INTO items (name) VALUES (?)", ("alpha",))

        with db.session() as conn:
            row = conn.execute("SELECT name FROM items").fetchone()
            assert row is not None
            assert row["name"] == "alpha"
    finally:
        db.disconnect()


def test_sqlite_session_rolls_back_on_error() -> None:
    db = SQLiteDatabase()
    db.connect()
    try:
        with db.session() as conn:
            conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")

        with pytest.raises(ValueError, match="boom"):
            with db.session() as conn:
                conn.execute("INSERT INTO items (name) VALUES (?)", ("beta",))
                raise ValueError("boom")

        with db.session() as conn:
            rows = conn.execute("SELECT name FROM items").fetchall()
            assert rows == []
    finally:
        db.disconnect()


def test_sqlite_session_raises_when_disconnected() -> None:
    db = SQLiteDatabase()
    with pytest.raises(RuntimeError, match="Database is not connected"):
        with db.session():
            pass


def test_sqlite_connect_is_idempotent() -> None:
    db = SQLiteDatabase()
    db.connect()
    try:
        with db.session() as conn:
            conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
            conn.execute("INSERT INTO items (name) VALUES (?)", ("alpha",))

        db.connect()

        with db.session() as conn:
            row = conn.execute("SELECT name FROM items").fetchone()
            assert row is not None
            assert row["name"] == "alpha"
    finally:
        db.disconnect()


def test_sqlite_disconnect_is_idempotent() -> None:
    db = SQLiteDatabase()
    db.disconnect()

    db.connect()
    db.disconnect()
    db.disconnect()
    assert db.ping() is False


def test_sqlite_ping_returns_false_on_sqlite_error() -> None:
    db = SQLiteDatabase()
    db.connect()
    assert db._connection is not None
    db._connection.close()

    assert db.ping() is False


def test_sqlite_file_path_persists_across_reconnect(tmp_path: Path) -> None:
    db_file = str(tmp_path / "test.db")
    db = SQLiteDatabase(db_path=db_file)
    db.connect()
    try:
        with db.session() as conn:
            conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
            conn.execute("INSERT INTO items (name) VALUES (?)", ("persisted",))
    finally:
        db.disconnect()

    db.connect()
    try:
        with db.session() as conn:
            row = conn.execute("SELECT name FROM items").fetchone()
            assert row is not None
            assert row["name"] == "persisted"
    finally:
        db.disconnect()


def test_sqlite_reconnect_after_disconnect() -> None:
    db = SQLiteDatabase()
    db.connect()
    db.disconnect()
    assert db.ping() is False

    db.connect()
    try:
        assert db.ping() is True
        with db.session() as conn:
            result = conn.execute("SELECT 1 AS value").fetchone()
            assert result is not None
            assert result["value"] == 1
    finally:
        db.disconnect()
