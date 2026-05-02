"""Tests for the CSV -> DuckDB ingestion layer."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from pipeline.ingest import BRONZE_SCHEMA, ingest_all


@pytest.fixture
def warehouse(tmp_path: Path) -> Path:
    return tmp_path / "warehouse.duckdb"


class TestIngestAll:
    def test_loads_all_four_tables(self, tiny_dataset: Path, warehouse: Path) -> None:
        summary = ingest_all(tiny_dataset, warehouse)
        assert summary.keys() == {"customers", "products", "orders", "returns"}
        assert all(v > 0 for v in summary.values())

    def test_tables_are_queryable_via_bronze_schema(
        self, tiny_dataset: Path, warehouse: Path
    ) -> None:
        ingest_all(tiny_dataset, warehouse)
        con = duckdb.connect(str(warehouse), read_only=True)
        try:
            for table in ("customers", "products", "orders", "returns"):
                count = con.execute(
                    f"select count(*) from {BRONZE_SCHEMA}.{table}"
                ).fetchone()[0]
                assert count > 0
        finally:
            con.close()

    def test_idempotent_when_re_run(self, tiny_dataset: Path, warehouse: Path) -> None:
        summary_first = ingest_all(tiny_dataset, warehouse)
        summary_second = ingest_all(tiny_dataset, warehouse)
        assert summary_first == summary_second

    def test_missing_csv_raises(self, tmp_path: Path, warehouse: Path) -> None:
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        with pytest.raises(FileNotFoundError):
            ingest_all(empty_dir, warehouse)
