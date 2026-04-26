from __future__ import annotations

from datetime import date as Date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_serializer, field_validator

TransactionType = Literal["income", "expense"]


def format_money(value: Decimal) -> str:
    return f"{value:.2f}"


class ApiModel(BaseModel):
    """Base model for API schemas."""


class CategoryCreate(ApiModel):
    name: str = Field(..., min_length=1, max_length=80, examples=["Food"])

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.strip().split())
        if not normalized:
            raise ValueError("Category name cannot be empty")
        return normalized


class CategoryRead(ApiModel):
    id: int
    name: str


class TransactionCreate(ApiModel):
    type: TransactionType = Field(..., examples=["expense"])
    amount: Decimal = Field(..., gt=Decimal("0"), max_digits=12, decimal_places=2, examples=["1299.90"])
    category_id: int | None = Field(default=None, examples=[1])
    description: str = Field(default="", max_length=255, examples=["Groceries"])
    date: Date = Field(default_factory=Date.today, examples=["2026-04-25"])

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        return " ".join(value.strip().split())


class TransactionRead(ApiModel):
    id: int
    type: TransactionType
    amount: Decimal
    category_id: int | None
    category_name: str | None
    description: str
    date: Date
    created_at: str

    @field_serializer("amount")
    def serialize_amount(self, value: Decimal) -> str:
        return format_money(value)


class CategoryExpense(ApiModel):
    category_name: str
    total: Decimal

    @field_serializer("total")
    def serialize_total(self, value: Decimal) -> str:
        return format_money(value)


class MonthlyStats(ApiModel):
    year: int
    month: int
    income: Decimal
    expense: Decimal
    balance: Decimal
    expenses_by_category: list[CategoryExpense]

    @field_serializer("income", "expense", "balance")
    def serialize_money(self, value: Decimal) -> str:
        return format_money(value)
