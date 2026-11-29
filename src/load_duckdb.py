"""Reproducible local DuckDB loader for Phase 2 temporary SQL execution.

Loads data/processed/employee_workforce_cleaned.csv into a local DuckDB database
using the DuckDB-adapted relational schema (sql/duckdb/01_schema.sql) idempotently,
without altering the MySQL 8 reference implementation.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.load_mysql import JOB_ROLE_BASE_SALARY, PROCESSED_CSV_PATH

DUCKDB_PATH = Path("data/duckdb/hr_workforce.duckdb")
DUCKDB_SCHEMA_PATH = Path("sql/duckdb/01_schema.sql")


def prepare_duckdb_dataframe(csv_path: Path = PROCESSED_CSV_PATH) -> pd.DataFrame:
    """Read processed CSV and normalize date/boolean types for DuckDB loading."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Processed CSV not found: {csv_path}")
    df = pd.read_csv(csv_path, keep_default_na=True)
    df["hire_date"] = pd.to_datetime(df["hire_date"], format="%Y-%m-%d", errors="raise").dt.date
    for bcol in ["resigned", "flag_implausible_hire_age", "flag_promo_at_zero_tenure"]:
        df[bcol] = df[bcol].astype(bool)
    return df


def load_into_duckdb(
    db_path: Path = DUCKDB_PATH,
    schema_path: Path = DUCKDB_SCHEMA_PATH,
    csv_path: Path = PROCESSED_CSV_PATH,
) -> dict[str, int]:
    """Create schema and idempotently load normalized tables into DuckDB."""
    if not schema_path.exists():
        raise FileNotFoundError(f"DuckDB schema SQL not found: {schema_path}")

    df = prepare_duckdb_dataframe(csv_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    dept_names = sorted(df["department"].dropna().unique().tolist())
    dept_df = pd.DataFrame(
        {
            "department_id": list(range(1, len(dept_names) + 1)),
            "department_name": dept_names,
        }
    )

    role_names = sorted(df["job_title"].dropna().unique().tolist())
    role_rows = []
    for idx, role in enumerate(role_names, start=1):
        if role not in JOB_ROLE_BASE_SALARY:
            raise ValueError(f"Unmapped job_title for base_monthly_salary: {role!r}")
        role_rows.append(
            {
                "job_role_id": idx,
                "job_title": role,
                "base_monthly_salary": JOB_ROLE_BASE_SALARY[role],
            }
        )
    role_df = pd.DataFrame(role_rows)

    dept_map = dict(zip(dept_df["department_name"], dept_df["department_id"]))
    role_map = dict(zip(role_df["job_title"], role_df["job_role_id"]))

    emp_df = df.copy()
    emp_df["department_id"] = emp_df["department"].map(dept_map).astype(int)
    emp_df["job_role_id"] = emp_df["job_title"].map(role_map).astype(int)

    emp_cols = [
        "employee_id",
        "department_id",
        "job_role_id",
        "gender",
        "age",
        "education_level",
        "hire_date",
        "hire_year",
        "years_at_company",
        "resigned",
        "performance_score",
        "monthly_salary",
        "work_hours_per_week",
        "projects_handled",
        "overtime_hours",
        "sick_days",
        "remote_work_frequency",
        "team_size",
        "training_hours",
        "promotions",
        "employee_satisfaction_score",
        "implied_age_at_hire",
        "flag_implausible_hire_age",
        "flag_promo_at_zero_tenure",
    ]
    emp_load_df = emp_df[emp_cols]

    con = duckdb.connect(str(db_path))
    try:
        schema_sql = schema_path.read_text(encoding="utf-8")

        con.register("stage_departments", dept_df)
        con.register("stage_job_roles", role_df)
        con.register("stage_employees", emp_load_df)

        con.execute("BEGIN TRANSACTION")
        # Recreate tables in FK-safe order for 100% idempotent, duplicate-free reloads
        con.execute("DROP VIEW IF EXISTS vw_employee_plausible_cohort")
        con.execute("DROP VIEW IF EXISTS vw_employee_workforce")
        con.execute("DROP TABLE IF EXISTS employees")
        con.execute("DROP TABLE IF EXISTS departments")
        con.execute("DROP TABLE IF EXISTS job_roles")
        con.execute(schema_sql)

        con.execute("INSERT INTO departments SELECT department_id, department_name FROM stage_departments")
        con.execute(
            "INSERT INTO job_roles SELECT job_role_id, job_title, base_monthly_salary FROM stage_job_roles"
        )
        col_list_sql = ", ".join(emp_cols)
        con.execute(
            f"INSERT INTO employees ({col_list_sql}) SELECT {col_list_sql} FROM stage_employees"
        )
        con.execute("COMMIT")

        dept_cnt = int(con.execute("SELECT COUNT(*) FROM departments").fetchone()[0])
        role_cnt = int(con.execute("SELECT COUNT(*) FROM job_roles").fetchone()[0])
        emp_cnt = int(con.execute("SELECT COUNT(*) FROM employees").fetchone()[0])
    except Exception:
        try:
            con.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        con.close()

    if emp_cnt != len(df):
        raise RuntimeError(f"DuckDB row count mismatch: expected {len(df)}, found {emp_cnt}.")

    return {
        "departments_count": dept_cnt,
        "job_roles_count": role_cnt,
        "employees_count": emp_cnt,
        "source_rows_processed": int(len(df)),
    }


def main() -> None:
    counts = load_into_duckdb()
    print(
        f"DuckDB load successful ({DUCKDB_PATH}):",
        f"departments={counts['departments_count']},",
        f"job_roles={counts['job_roles_count']},",
        f"employees={counts['employees_count']}",
    )


if __name__ == "__main__":
    main()
