from __future__ import annotations

import calendar
import sqlite3
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.schemas import TransactionCreate, TransactionType


class DuplicateCategoryError(Exception):
    """Raised when a category name already exists."""


class CategoryNotFoundError(Exception):
    """Raised when category_id does not point to an existing category."""


class TransactionNotFoundError(Exception):
    """Raised when transaction id does not exist."""


def money_to_cents(amount: Decimal) -> int:
    """Convert decimal money value to integer minor units for safer storage."""
    return int((amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def cents_to_money(cents: int) -> Decimal:
    return (Decimal(cents) / Decimal("100")).quantize(Decimal("0.01"))


def row_to_category(row: sqlite3.Row) -> dict[str, Any]:
    return {"id": row["id"], "name": row["name"]}


def row_to_transaction(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "type": row["type"],
        "amount": cents_to_money(row["amount_cents"]),
        "category_id": row["category_id"],
        "category_name": row["category_name"],
        "description": row["description"],
        "date": row["date"],
        "created_at": row["created_at"],
    }


def create_category(connection: sqlite3.Connection, name: str) -> dict[str, Any]:
    try:
        cursor = connection.execute("INSERT INTO categories(name) VALUES (?)", (name,))
        connection.commit()
    except sqlite3.IntegrityError as error:
        raise DuplicateCategoryError(name) from error

    return get_category(connection, cursor.lastrowid)


def list_categories(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = connection.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
    return [row_to_category(row) for row in rows]


def get_category(connection: sqlite3.Connection, category_id: int) -> dict[str, Any] | None:
    row = connection.execute("SELECT id, name FROM categories WHERE id = ?", (category_id,)).fetchone()
    return row_to_category(row) if row else None


def create_transaction(connection: sqlite3.Connection, payload: TransactionCreate) -> dict[str, Any]:
    if payload.category_id is not None and get_category(connection, payload.category_id) is None:
        raise CategoryNotFoundError(payload.category_id)

    cursor = connection.execute(
        """
        INSERT INTO transactions(type, amount_cents, category_id, description, date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            payload.type,
            money_to_cents(payload.amount),
            payload.category_id,
            payload.description,
            payload.date.isoformat(),
        ),
    )
    connection.commit()
    return get_transaction(connection, cursor.lastrowid)


def get_transaction(connection: sqlite3.Connection, transaction_id: int) -> dict[str, Any]:
    row = connection.execute(
        """
        SELECT
            t.id,
            t.type,
            t.amount_cents,
            t.category_id,
            c.name AS category_name,
            t.description,
            t.date,
            t.created_at
        FROM transactions t
        LEFT JOIN categories c ON c.id = t.category_id
        WHERE t.id = ?
        """,
        (transaction_id,),
    ).fetchone()
    if row is None:
        raise TransactionNotFoundError(transaction_id)
    return row_to_transaction(row)


def list_transactions(
    connection: sqlite3.Connection,
    transaction_type: TransactionType | None = None,
    category_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[dict[str, Any]]:
    filters: list[str] = []
    params: list[Any] = []

    if transaction_type is not None:
        filters.append("t.type = ?")
        params.append(transaction_type)
    if category_id is not None:
        filters.append("t.category_id = ?")
        params.append(category_id)
    if date_from is not None:
        filters.append("t.date >= ?")
        params.append(date_from.isoformat())
    if date_to is not None:
        filters.append("t.date <= ?")
        params.append(date_to.isoformat())

    where_clause = "WHERE " + " AND ".join(filters) if filters else ""
    rows = connection.execute(
        f"""
        SELECT
            t.id,
            t.type,
            t.amount_cents,
            t.category_id,
            c.name AS category_name,
            t.description,
            t.date,
            t.created_at
        FROM transactions t
        LEFT JOIN categories c ON c.id = t.category_id
        {where_clause}
        ORDER BY t.date DESC, t.id DESC
        """,
        params,
    ).fetchall()
    return [row_to_transaction(row) for row in rows]


def month_range(year: int, month: int) -> tuple[str, str]:
    _, last_day = calendar.monthrange(year, month)
    start = date(year, month, 1).isoformat()
    end = date(year, month, last_day).isoformat()
    return start, end


def monthly_statistics(connection: sqlite3.Connection, year: int, month: int) -> dict[str, Any]:
    start, end = month_range(year, month)

    totals = {"income": 0, "expense": 0}
    rows = connection.execute(
        """
        SELECT type, COALESCE(SUM(amount_cents), 0) AS total_cents
        FROM transactions
        WHERE date >= ? AND date <= ?
        GROUP BY type
        """,
        (start, end),
    ).fetchall()
    for row in rows:
        totals[row["type"]] = row["total_cents"]

    category_rows = connection.execute(
        """
        SELECT COALESCE(c.name, 'No category') AS category_name,
               COALESCE(SUM(t.amount_cents), 0) AS total_cents
        FROM transactions t
        LEFT JOIN categories c ON c.id = t.category_id
        WHERE t.type = 'expense' AND t.date >= ? AND t.date <= ?
        GROUP BY COALESCE(c.name, 'No category')
        ORDER BY total_cents DESC
        """,
        (start, end),
    ).fetchall()

    income = cents_to_money(totals["income"])
    expense = cents_to_money(totals["expense"])

    return {
        "year": year,
        "month": month,
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "expenses_by_category": [
            {
                "category_name": row["category_name"],
                "total": cents_to_money(row["total_cents"]),
            }
            for row in category_rows
        ],
    }
