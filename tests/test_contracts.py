"""Tests for the Pydantic data contracts."""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from pipeline.contracts import (
    CustomerRecord,
    OrderRecord,
    ProductRecord,
    ReturnRecord,
)


class TestCustomerRecord:
    def test_valid(self) -> None:
        c = CustomerRecord(
            customer_id=1,
            full_name="Jane Doe",
            email="jane@example.com",
            country_code="us",
            signup_at=datetime(2024, 1, 15),
            segment="retail",
        )
        assert c.country_code == "US"
        assert c.email == "jane@example.com"

    def test_invalid_email_rejected(self) -> None:
        with pytest.raises(ValidationError):
            CustomerRecord(
                customer_id=1,
                full_name="Jane Doe",
                email="not-an-email",
                country_code="US",
                signup_at=datetime(2024, 1, 15),
                segment="retail",
            )

    def test_unknown_segment_rejected(self) -> None:
        with pytest.raises(ValidationError):
            CustomerRecord(
                customer_id=1,
                full_name="Jane Doe",
                email="jane@example.com",
                country_code="US",
                signup_at=datetime(2024, 1, 15),
                segment="partner",
            )

    def test_zero_customer_id_rejected(self) -> None:
        with pytest.raises(ValidationError):
            CustomerRecord(
                customer_id=0,
                full_name="Jane Doe",
                email="jane@example.com",
                country_code="US",
                signup_at=datetime(2024, 1, 15),
                segment="retail",
            )


class TestProductRecord:
    def test_valid(self) -> None:
        p = ProductRecord(
            product_id=1,
            name="Acme Widget",
            category="Electronics",
            unit_cost=5.00,
            unit_price=12.99,
            is_active=True,
        )
        assert p.unit_price == 12.99
        assert p.unit_cost == 5.00
        assert p.is_active is True

    def test_price_below_cost_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ProductRecord(
                product_id=1,
                name="Acme Widget",
                category="Electronics",
                unit_cost=12.00,
                unit_price=10.00,
                is_active=True,
            )

    def test_negative_cost_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ProductRecord(
                product_id=1,
                name="Acme Widget",
                category="Electronics",
                unit_cost=-1.00,
                unit_price=10.00,
                is_active=True,
            )


class TestOrderRecord:
    def test_valid(self) -> None:
        o = OrderRecord(
            order_id=1,
            customer_id=1,
            product_id=1,
            quantity=3,
            unit_price=19.99,
            discount=0.10,
            total_amount=53.97,
            ordered_at=datetime(2024, 6, 1, 10, 30),
            payment_method="credit_card",
        )
        assert o.quantity == 3

    def test_excessive_quantity_rejected(self) -> None:
        with pytest.raises(ValidationError):
            OrderRecord(
                order_id=1,
                customer_id=1,
                product_id=1,
                quantity=500,
                unit_price=19.99,
                discount=0.10,
                total_amount=53.97,
                ordered_at=datetime(2024, 6, 1, 10, 30),
                payment_method="credit_card",
            )

    def test_discount_above_one_rejected(self) -> None:
        with pytest.raises(ValidationError):
            OrderRecord(
                order_id=1,
                customer_id=1,
                product_id=1,
                quantity=3,
                unit_price=19.99,
                discount=1.5,
                total_amount=53.97,
                ordered_at=datetime(2024, 6, 1, 10, 30),
                payment_method="credit_card",
            )

    def test_unknown_payment_method_rejected(self) -> None:
        with pytest.raises(ValidationError):
            OrderRecord(
                order_id=1,
                customer_id=1,
                product_id=1,
                quantity=3,
                unit_price=19.99,
                discount=0.10,
                total_amount=53.97,
                ordered_at=datetime(2024, 6, 1, 10, 30),
                payment_method="bitcoin",
            )


class TestReturnRecord:
    def test_valid(self) -> None:
        r = ReturnRecord(
            return_id=1,
            order_id=42,
            returned_at=datetime(2024, 6, 15),
            reason="Wrong size",
            refund_amount=19.99,
        )
        assert r.order_id == 42

    def test_negative_refund_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ReturnRecord(
                return_id=1,
                order_id=42,
                returned_at=datetime(2024, 6, 15),
                reason="Wrong size",
                refund_amount=-5.00,
            )
