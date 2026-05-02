"""Shared pytest fixtures for the retail analytics pipeline."""

from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.generate import GenerationConfig, generate_dataset


@pytest.fixture(scope="session")
def tiny_dataset(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Generate a tiny deterministic dataset once per test session."""

    out = tmp_path_factory.mktemp("raw")
    generate_dataset(
        out,
        GenerationConfig(
            customers=25,
            products=10,
            orders=100,
            return_rate=0.1,
            seed=7,
        ),
    )
    return out
