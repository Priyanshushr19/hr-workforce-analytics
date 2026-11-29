"""Offline verification tests for Phase 2 SQL assets, loader prep, and reconciliation logic."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.load_duckdb import load_into_duckdb
from src.load_mysql import MySQLConfig, prepare_dataframe
from src.reconcile_sql import compute_pandas_benchmarks, reconcile_sql_with_pandas
from src.run_sql_queries import parse_named_queries


def test_business_queries_count_and_unique_ids() -> None:
    mysql_queries = parse_named_queries(Path("sql/02_business_queries.sql"))
    duckdb_queries = parse_named_queries(Path("sql/duckdb/02_business_queries.sql"))
    assert 30 <= len(mysql_queries) <= 35
    assert [name for name, _ in mysql_queries] == [name for name, _ in duckdb_queries]

    names = [name for name, _ in mysql_queries]
    assert len(names) == len(set(names)), "Duplicate query IDs found."

    full_sql = "\n".join(sql for _, sql in mysql_queries).upper()
    for required_construct in ["WITH ", "CASE ", "RANK()", "DENSE_RANK()", "ROW_NUMBER()", "NTILE(", "LAG(", "LEAD("]:
        assert required_construct in full_sql, f"Missing expected SQL construct: {required_construct}"
    assert "ANNUAL_ATTRITION_RATE" not in full_sql


def test_prepare_dataframe_shapes_and_types() -> None:
    df = prepare_dataframe()
    assert df.shape == (100_000, 24)
    assert df["resigned"].isin([0, 1]).all()
    assert df["hire_date"].notna().all()


def test_mysql_config_requires_env_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MYSQL_USER", raising=False)
    monkeypatch.delenv("MYSQL_PASSWORD", raising=False)
    # Prevent .env in cwd from leaking if absent/present
    with pytest.raises(EnvironmentError):
        MySQLConfig.from_env()


def test_pandas_benchmarks_sanity() -> None:
    bench = compute_pandas_benchmarks()
    assert bench["overall"]["total_employees"] == 100_000
    assert bench["overall"]["resigned_employees"] == 10_010
    assert bench["overall"]["overall_resignation_share_pct"] == 10.01
    assert len(bench["by_department"]) == 9


def test_duckdb_idempotent_reload_and_reconciliation() -> None:
    counts = load_into_duckdb()
    assert counts == {
        "departments_count": 9,
        "job_roles_count": 7,
        "employees_count": 100_000,
        "source_rows_processed": 100_000,
    }
    summary = reconcile_sql_with_pandas(sql_engine="DuckDB 2.0.1")
    assert summary["all_checks_passed"] is True
