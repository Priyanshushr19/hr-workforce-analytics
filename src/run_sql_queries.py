"""Execute all named MySQL 8 queries in sql/02_business_queries.sql and export CSVs (Task 4)."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.load_mysql import MySQLConfig, build_engine

QUERIES_SQL_PATH = Path("sql/02_business_queries.sql")
EXPORT_DIR = Path("data/exports/sql")

QUERY_HEADER_RE = re.compile(r"^--\s*\[QUERY:\s*([a-zA-Z0-9_]+)\s*\]\s*$")


def parse_named_queries(sql_path: Path = QUERIES_SQL_PATH) -> list[tuple[str, str]]:
    """Parse `-- [QUERY: <name>]` blocks from a SQL file into (name, sql) pairs."""
    if not sql_path.exists():
        raise FileNotFoundError(f"Query file not found: {sql_path}")

    lines = sql_path.read_text(encoding="utf-8").splitlines()
    queries: list[tuple[str, str]] = []
    current_name: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal current_name, buffer
        if current_name is not None:
            sql_lines = [ln for ln in buffer if not ln.lstrip().startswith("--")]
            sql_text = "\n".join(sql_lines).strip().rstrip(";").strip()
            if not sql_text:
                raise ValueError(f"Empty SQL body for query {current_name!r}")
            queries.append((current_name, sql_text))
        current_name = None
        buffer = []

    for line in lines:
        match = QUERY_HEADER_RE.match(line.strip())
        if match:
            flush()
            current_name = match.group(1)
        elif current_name is not None:
            buffer.append(line)

    flush()
    return queries


def export_all_queries(
    sql_path: Path = QUERIES_SQL_PATH,
    export_dir: Path = EXPORT_DIR,
) -> list[dict[str, object]]:
    """Run every parsed query against MySQL 8 and save results as CSVs."""
    queries = parse_named_queries(sql_path)
    cfg = MySQLConfig.from_env()
    engine = build_engine(cfg, include_database=True)
    export_dir.mkdir(parents=True, exist_ok=True)

    results_meta: list[dict[str, object]] = []
    try:
        with engine.connect() as conn:
            for query_id, sql_text in queries:
                df = pd.read_sql_query(text(sql_text), conn)
                out_csv = export_dir / f"{query_id}.csv"
                df.to_csv(out_csv, index=False)
                results_meta.append(
                    {
                        "query_id": query_id,
                        "rows": int(df.shape[0]),
                        "columns": int(df.shape[1]),
                        "csv_path": str(out_csv),
                    }
                )
                print(f"Exported {query_id}: {df.shape[0]} rows -> {out_csv}")
    finally:
        engine.dispose()

    return results_meta


def main() -> None:
    try:
        meta = export_all_queries()
        print(f"Successfully executed and exported {len(meta)} MySQL queries to {EXPORT_DIR}.")
    except (EnvironmentError, FileNotFoundError, ValueError, SQLAlchemyError) as exc:
        print(f"ERROR executing SQL queries: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
