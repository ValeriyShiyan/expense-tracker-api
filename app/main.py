from __future__ import annotations

import sqlite3
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status

from app.database import get_connection, init_db
from app.repositories import (
    CategoryNotFoundError,
    DuplicateCategoryError,
    create_category,
    create_transaction,
    list_categories,
    list_transactions,
    monthly_statistics,
)
from app.schemas import CategoryCreate, CategoryRead, MonthlyStats, TransactionCreate, TransactionRead, TransactionType


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Expense Tracker API",
    description="REST API for tracking income, expenses, categories and monthly budget statistics.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def add_category(
    payload: CategoryCreate,
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> dict:
    try:
        return create_category(connection, payload.name)
    except DuplicateCategoryError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category with this name already exists",
        ) from error


@app.get("/categories", response_model=list[CategoryRead])
def get_categories(connection: Annotated[sqlite3.Connection, Depends(get_connection)]) -> list[dict]:
    return list_categories(connection)


@app.post("/transactions", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def add_transaction(
    payload: TransactionCreate,
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> dict:
    try:
        return create_transaction(connection, payload)
    except CategoryNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        ) from error


@app.get("/transactions", response_model=list[TransactionRead])
def get_transactions(
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
    transaction_type: Annotated[TransactionType | None, Query(alias="type")] = None,
    category_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[dict]:
    return list_transactions(
        connection=connection,
        transaction_type=transaction_type,
        category_id=category_id,
        date_from=date_from,
        date_to=date_to,
    )


@app.get("/statistics/monthly", response_model=MonthlyStats)
def get_monthly_statistics(
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
    year: Annotated[int, Query(ge=2000, le=2100)],
    month: Annotated[int, Query(ge=1, le=12)],
) -> dict:
    return monthly_statistics(connection, year, month)
