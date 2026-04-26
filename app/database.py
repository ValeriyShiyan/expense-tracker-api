from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "expense_tracker.db"


def get_db_path() -> str:
    """Return database path from env or the default project database path."""
    return os.environ.get("EXPENSE_TRACKER_DB", str(DEFAULT_DB_PATH))


def connect(db_path: str | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with rows available as dictionaries."""
    connection = sqlite3.connect(db_path or get_db_path(), check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path: str | None = None) -> None:
    """Create database tables if they do not exist."""
    with connect(db_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
                category_id INTEGER,
                description TEXT NOT NULL DEFAULT '',
                date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_date
                ON transactions(date);

            CREATE INDEX IF NOT EXISTS idx_transactions_type
                ON transactions(type);
            """
        )


def get_connection() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: open one DB connection per request."""
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()
