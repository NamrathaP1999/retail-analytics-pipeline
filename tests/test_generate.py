"""Tests for the synthetic data generator."""

from __future__ import annotations

import csv
from pathlib import Path


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


class TestGenerator:
    def test_writes_four_csvs(self, tiny_dataset: Path) -> None:
        expected = {"customers.csv", "products.csv", "orders.csv", "returns.csv"}
        actual = {p.name for p in tiny_dataset.iterdir()}
        assert expected.issubset(actual)

    def test_customer_row_count_matches_config(self, tiny_dataset: Path) -> None:
        rows = _read_csv(tiny_dataset / "customers.csv")
        assert len(rows) == 25

    def test_orders_reference_valid_customers_and_products(
        self, tiny_dataset: Path
    ) -> None:
        customers = {row["customer_id"] for row in _read_csv(tiny_dataset / "customers.csv")}
        products = {row["product_id"] for row in _read_csv(tiny_dataset / "products.csv")}
        for order in _read_csv(tiny_dataset / "orders.csv"):
            assert order["customer_id"] in customers
            assert order["product_id"] in products

    def test_returns_reference_valid_orders(self, tiny_dataset: Path) -> None:
        orders = {row["order_id"] for row in _read_csv(tiny_dataset / "orders.csv")}
        returns = _read_csv(tiny_dataset / "returns.csv")
        assert len(returns) >= 1
        for r in returns:
            assert r["order_id"] in orders

    def test_products_have_price_above_cost(self, tiny_dataset: Path) -> None:
        for row in _read_csv(tiny_dataset / "products.csv"):
            assert float(row["unit_price"]) > float(row["unit_cost"])

    def test_customer_ids_are_unique(self, tiny_dataset: Path) -> None:
        ids = [row["customer_id"] for row in _read_csv(tiny_dataset / "customers.csv")]
        assert len(ids) == len(set(ids))
