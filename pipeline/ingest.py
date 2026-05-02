"""CSV to DuckDB ingestion with Pydantic validation.

The ingestion layer is the boundary between untrusted CSV files and the
warehouse. Every row is validated against a Pydantic contract from
``pipeline.contracts`` before it reaches DuckDB. Rows that fail validation
stop the load, which prevents silent schema drift from corrupting downstream
dbt models.

Run from the CLI:

.. code-block:: bash

    python -m pipeline.ingest --input-dir data/raw --database data/warehouse.duckdb

Or from Python:

.. code-block:: python

    from pathlib import Path
    from pipeline.ingest import ingest_all

    ingest_all(Path("data/raw"), Path("data/warehouse.duckdb"))
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl
import typer
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from pipeline.contracts import CONTRACTS

app = typer.Typer(add_completion=False, help="Ingest raw CSVs into the DuckDB bronze schema.")
console = Console()

BRONZE_SCHEMA = "bronze"


def validate_dataframe(df: pl.DataFrame, contract_name: str) -> int:
    """Validate every row in ``df`` against its Pydantic contract.

    Returns the number of valid rows. Raises ``ValueError`` on the first
    validation failure with details about which row and field failed.
    """

    contract = CONTRACTS[contract_name]
    rows = df.to_dicts()
    for i, row in enumerate(rows):
        try:
            contract.model_validate(row)
        except ValidationError as exc:
            msg = f"Validation failed in {contract_name} at row {i + 1}:\n{exc}"
            raise ValueError(msg) from exc
    return len(rows)


def _load_csv(path: Path) -> pl.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Expected CSV not found: {path}")
    return pl.read_csv(path, try_parse_dates=True)


def ingest_table(
    con: duckdb.DuckDBPyConnection,
    csv_path: Path,
    table_name: str,
) -> int:
    """Validate a CSV and load it into ``bronze.<table_name>``.

    Returns the number of rows written.
    """

    df = _load_csv(csv_path)
    row_count = validate_dataframe(df, table_name)

    con.execute(f"CREATE SCHEMA IF NOT EXISTS {BRONZE_SCHEMA}")
    con.execute(f"DROP TABLE IF EXISTS {BRONZE_SCHEMA}.{table_name}")
    con.register("staged_df", df)
    con.execute(
        f"CREATE TABLE {BRONZE_SCHEMA}.{table_name} AS SELECT * FROM staged_df"
    )
    con.unregister("staged_df")
    return row_count


def ingest_all(input_dir: Path, database: Path) -> dict[str, int]:
    """Ingest all known tables from ``input_dir`` into the DuckDB ``database``."""

    input_dir = Path(input_dir)
    database = Path(database)
    database.parent.mkdir(parents=True, exist_ok=True)

    console.rule("[bold]Ingesting raw CSVs into DuckDB bronze schema")
    summary: dict[str, int] = {}
    con = duckdb.connect(str(database))
    try:
        for table_name in CONTRACTS:
            csv_path = input_dir / f"{table_name}.csv"
            rows = ingest_table(con, csv_path, table_name)
            summary[table_name] = rows
    finally:
        con.close()

    _print_summary(summary)
    return summary


def _print_summary(summary: dict[str, int]) -> None:
    table = Table(title="Bronze load summary", show_edge=True)
    table.add_column("Table", style="cyan")
    table.add_column("Rows", justify="right", style="green")
    for name, rows in summary.items():
        table.add_row(f"bronze.{name}", f"{rows:,}")
    console.print(table)


@app.command()
def main(
    input_dir: Path = typer.Option(Path("data/raw"), help="Directory containing the raw CSVs."),
    database: Path = typer.Option(
        Path("data/warehouse.duckdb"), help="DuckDB database file to write into."
    ),
) -> None:
    """Ingest all raw CSVs into the DuckDB bronze schema."""

    ingest_all(input_dir, database)


if __name__ == "__main__":
    app()
