"""Synthetic retail data generator.

Generates realistic e-commerce transactional data using Faker and writes
four CSV tables to a target directory:

- ``customers.csv``    One row per registered customer.
- ``products.csv``     Catalog of products with price and cost.
- ``orders.csv``       Order line items joining customers and products.
- ``returns.csv``      A subset of orders that were returned.

Run from the CLI:

.. code-block:: bash

    python -m pipeline.generate --customers 1000 --products 300 --orders 20000

Or programmatically:

.. code-block:: python

    from pathlib import Path
    from pipeline.generate import generate_dataset

    generate_dataset(Path("data/raw"), customers=500, products=200, orders=5000)
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import typer
from faker import Faker
from rich.console import Console
from rich.progress import track

app = typer.Typer(add_completion=False, help="Generate synthetic retail data for the warehouse.")
console = Console()

_CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home & Kitchen",
    "Books",
    "Toys & Games",
    "Beauty",
    "Sports & Outdoors",
    "Grocery",
]

_RETURN_REASONS = [
    "Wrong size",
    "Damaged on arrival",
    "Not as described",
    "Changed mind",
    "Found better price",
    "Arrived late",
    "Quality below expectation",
]

_PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "apple_pay", "google_pay"]


@dataclass(frozen=True)
class GenerationConfig:
    """Parameters controlling the synthetic data volumes."""

    customers: int = 1_000
    products: int = 300
    orders: int = 20_000
    return_rate: float = 0.06
    seed: int = 42
    start_date: datetime = datetime(2023, 1, 1)
    end_date: datetime = datetime(2025, 12, 31)


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _generate_customers(faker: Faker, config: GenerationConfig) -> list[list]:
    rows: list[list] = []
    for customer_id in track(
        range(1, config.customers + 1), description="Generating customers", console=console
    ):
        profile = faker.simple_profile()
        signup = faker.date_time_between(start_date=config.start_date, end_date=config.end_date)
        rows.append(
            [
                customer_id,
                profile["name"],
                f"{profile['username']}@{faker.free_email_domain()}",
                faker.country_code(),
                signup.isoformat(),
                random.choice(["retail", "wholesale", "enterprise"]),
            ]
        )
    return rows


def _generate_products(faker: Faker, config: GenerationConfig) -> list[list]:
    rows: list[list] = []
    for product_id in track(
        range(1, config.products + 1), description="Generating products", console=console
    ):
        cost = round(random.uniform(2.0, 400.0), 2)
        price = round(cost * random.uniform(1.15, 3.5), 2)
        rows.append(
            [
                product_id,
                faker.catch_phrase(),
                random.choice(_CATEGORIES),
                cost,
                price,
                random.choice([True, False]),
            ]
        )
    return rows


def _generate_orders(
    faker: Faker,
    config: GenerationConfig,
    customer_ids: list[int],
    products: list[list],
) -> list[list]:
    rows: list[list] = []
    product_index = {p[0]: p for p in products}
    for order_id in track(
        range(1, config.orders + 1), description="Generating orders", console=console
    ):
        product_id = random.choice(list(product_index.keys()))
        unit_price = product_index[product_id][4]
        quantity = random.choices([1, 2, 3, 4, 5], weights=[60, 20, 10, 6, 4])[0]
        order_ts = faker.date_time_between(
            start_date=config.start_date, end_date=config.end_date
        )
        discount = round(random.choice([0, 0, 0, 0.05, 0.10, 0.15]), 2)
        rows.append(
            [
                order_id,
                random.choice(customer_ids),
                product_id,
                quantity,
                unit_price,
                discount,
                round(unit_price * quantity * (1 - discount), 2),
                order_ts.isoformat(),
                random.choice(_PAYMENT_METHODS),
            ]
        )
    return rows


def _generate_returns(config: GenerationConfig, orders: list[list]) -> list[list]:
    return_count = max(1, int(len(orders) * config.return_rate))
    returned_orders = random.sample(orders, return_count)
    rows: list[list] = []
    for return_id, order in enumerate(
        track(returned_orders, description="Generating returns", console=console), start=1
    ):
        order_id = order[0]
        order_ts = datetime.fromisoformat(order[7])
        return_ts = order_ts + timedelta(days=random.randint(1, 45))
        rows.append(
            [
                return_id,
                order_id,
                return_ts.isoformat(),
                random.choice(_RETURN_REASONS),
                round(float(order[6]), 2),
            ]
        )
    return rows


def generate_dataset(
    output_dir: Path,
    config: GenerationConfig | None = None,
) -> dict[str, Path]:
    """Generate a full synthetic dataset and write four CSVs to ``output_dir``.

    Returns a dict mapping table name to the path of the CSV that was written.
    """

    config = config or GenerationConfig()
    random.seed(config.seed)
    faker = Faker()
    Faker.seed(config.seed)

    output_dir = Path(output_dir)
    console.rule(f"[bold]Generating synthetic retail dataset into {output_dir}")

    customer_rows = _generate_customers(faker, config)
    product_rows = _generate_products(faker, config)
    customer_ids = [row[0] for row in customer_rows]
    order_rows = _generate_orders(faker, config, customer_ids, product_rows)
    return_rows = _generate_returns(config, order_rows)

    paths = {
        "customers": output_dir / "customers.csv",
        "products": output_dir / "products.csv",
        "orders": output_dir / "orders.csv",
        "returns": output_dir / "returns.csv",
    }

    _write_csv(
        paths["customers"],
        ["customer_id", "full_name", "email", "country_code", "signup_at", "segment"],
        customer_rows,
    )
    _write_csv(
        paths["products"],
        ["product_id", "name", "category", "unit_cost", "unit_price", "is_active"],
        product_rows,
    )
    _write_csv(
        paths["orders"],
        [
            "order_id",
            "customer_id",
            "product_id",
            "quantity",
            "unit_price",
            "discount",
            "total_amount",
            "ordered_at",
            "payment_method",
        ],
        order_rows,
    )
    _write_csv(
        paths["returns"],
        ["return_id", "order_id", "returned_at", "reason", "refund_amount"],
        return_rows,
    )

    console.print(
        f"[green]Wrote {len(customer_rows)} customers, {len(product_rows)} products, "
        f"{len(order_rows)} orders, {len(return_rows)} returns."
    )
    return paths


@app.command()
def main(
    output_dir: Path = typer.Option(Path("data/raw"), help="Directory to write CSVs into."),
    customers: int = typer.Option(1_000, help="Number of customers to generate."),
    products: int = typer.Option(300, help="Number of products to generate."),
    orders: int = typer.Option(20_000, help="Number of orders to generate."),
    return_rate: float = typer.Option(0.06, help="Fraction of orders that are returned."),
    seed: int = typer.Option(42, help="Random seed for reproducibility."),
) -> None:
    """Generate synthetic retail data and write CSVs to the output directory."""

    config = GenerationConfig(
        customers=customers,
        products=products,
        orders=orders,
        return_rate=return_rate,
        seed=seed,
    )
    generate_dataset(output_dir, config)


if __name__ == "__main__":
    app()
