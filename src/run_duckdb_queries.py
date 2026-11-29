"""Execute all 32 DuckDB queries and export CSVs to data/exports/sql/."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from src.load_duckdb import DUCKDB_PATH
from src.run_sql_queries import EXPORT_DIR, parse_named_queries

DUCKDB_QUERIES_SQL_PATH = Path("sql/duckdb/02_business_queries.sql")
EXPORT_MANIFEST_PATH = Path("reports/duckdb_query_exports.json")


def export_all_duckdb_queries(
    db_path: Path = DUCKDB_PATH,
    sql_path: Path = DUCKDB_QUERIES_SQL_PATH,
    export_dir: Path = EXPORT_DIR,
) -> list[dict[str, object]]:
    """Run all 32 parsed DuckDB queries and write each result to CSV."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"DuckDB database not found at {db_path}. Run `python -m src.load_duckdb` first."
        )

    queries = parse_named_queries(sql_path)
    export_dir.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)
    manifest: list[dict[str, object]] = []
    try:
        for query_id, sql_text in queries:
            df = con.execute(sql_text).fetchdf()
            out_csv = export_dir / f"{query_id}.csv"
            df.to_csv(out_csv, index=False)
            manifest.append(
                {
                    "query_id": query_id,
                    "rows": int(df.shape[0]),
                    "columns": int(df.shape[1]),
                    "csv_path": str(out_csv),
                }
            )
            print(f"Exported {query_id}: {df.shape[0]} rows -> {out_csv}")
    finally:
        con.close()

    EXPORT_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    EXPORT_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    manifest = export_all_duckdb_queries()
    print(f"Executed and exported {len(manifest)} DuckDB queries to {EXPORT_DIR}.")


if __name__ == "__main__":
    main()
