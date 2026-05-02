"""Pydantic data contracts for the raw layer of the retail pipeline.

These models define the expected schema of each upstream CSV and are used by
``pipeline.ingest`` to validate every row before it lands in the warehouse.
They are deliberately *strict*: a single bad row will fail the load, which is
the right default when the upstream is a trusted internal system.

Loosen the validation (for example by wrapping failures in a ``try`` block and
emitting a quarantine table) when integrating with external, lower-trust
feeds.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

Segment = Literal["retail", "wholesale", "enterprise"]
PaymentMethod = Literal["credit_card", "debit_card", "paypal", "apple_pay", "google_pay"]


class CustomerRecord(BaseModel):
    """A single customer row from ``customers.csv``."""

    customer_id: int = Field(ge=1)
    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    country_code: str = Field(min_length=2, max_length=3)
    signup_at: datetime
    segment: Segment

    @field_validator("country_code")
    @classmethod
    def uppercase_country(cls, v: str) -> str:
        return v.upper()


class ProductRecord(BaseModel):
    """A single product row from ``products.csv``."""

    product_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=500)
    category: str = Field(min_length=1, max_length=100)
    unit_cost: float = Field(gt=0)
    unit_price: float = Field(gt=0)
    is_active: bool

    @field_validator("unit_price")
    @classmethod
    def price_not_below_cost(cls, v: float, info) -> float:
        cost = info.data.get("unit_cost")
        if cost is not None and v < cost:
            raise ValueError(f"unit_price ({v}) is below unit_cost ({cost})")
        return v


class OrderRecord(BaseModel):
    """A single order row from ``orders.csv``."""

    order_id: int = Field(ge=1)
    customer_id: int = Field(ge=1)
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1, le=100)
    unit_price: float = Field(gt=0)
    discount: float = Field(ge=0, le=1)
    total_amount: float = Field(ge=0)
    ordered_at: datetime
    payment_method: PaymentMethod


class ReturnRecord(BaseModel):
    """A single return row from ``returns.csv``."""

    return_id: int = Field(ge=1)
    order_id: int = Field(ge=1)
    returned_at: datetime
    reason: str = Field(min_length=1, max_length=200)
    refund_amount: float = Field(ge=0)


CONTRACTS = {
    "customers": CustomerRecord,
    "products": ProductRecord,
    "orders": OrderRecord,
    "returns": ReturnRecord,
}
