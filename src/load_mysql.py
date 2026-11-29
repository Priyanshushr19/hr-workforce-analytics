"""Reproducible MySQL 8 loader using SQLAlchemy and PyMySQL (Phase 2, Task 2).

Reads connection credentials strictly from environment variables (optionally via .env),
creates the schema from sql/01_schema.sql, and performs an idempotent upsert load of
data/processed/employee_workforce_cleaned.csv with zero duplicate records on reload.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

PROCESSED_CSV_PATH = Path("data/processed/employee_workforce_cleaned.csv")
SCHEMA_SQL_PATH = Path("sql/01_schema.sql")

JOB_ROLE_BASE_SALARY: dict[str, int] = {
    "Technician": 3500,
    "Analyst": 4000,
    "Specialist": 4500,
    "Developer": 5000,
    "Consultant": 5500,
    "Engineer": 6000,
    "Manager": 6000,
}


@dataclass(frozen=True)
class MySQLConfig:
    host: str
    port: int
    user: str
    password: str
    database: str

    @classmethod
    def from_env(cls) -> "MySQLConfig":
        load_dotenv()
        host = os.getenv("MYSQL_HOST", "127.0.0.1").strip()
        port_raw = os.getenv("MYSQL_PORT", "3306").strip()
        user = os.getenv("MYSQL_USER", "").strip()
        password = os.getenv("MYSQL_PASSWORD", "")
        database = os.getenv("MYSQL_DATABASE", "hr_workforce_analytics").strip()

        if not user or not password:
            raise EnvironmentError(
                "Missing MySQL credentials. Set MYSQL_USER and MYSQL_PASSWORD "
                "environment variables (or define them in a local .env file)."
            )
        try:
            port = int(port_raw)
        except ValueError as exc:
            raise ValueError(f"Invalid MYSQL_PORT value: {port_raw!r}") from exc

        return cls(host=host, port=port, user=user, password=password, database=database)

    def url(self, include_database: bool = True) -> str:
        user_enc = quote_plus(self.user)
        pwd_enc = quote_plus(self.password)
        db_part = f"/{quote_plus(self.database)}" if include_database else ""
        return f"mysql+pymysql://{user_enc}:{pwd_enc}@{self.host}:{self.port}{db_part}?charset=utf8mb4"


def build_engine(cfg: MySQLConfig, include_database: bool = True) -> Engine:
    """Create a SQLAlchemy Engine with PyMySQL driver."""
    return create_engine(
        cfg.url(include_database=include_database),
        pool_pre_ping=True,
        future=True,
    )


def initialize_schema(cfg: MySQLConfig, schema_path: Path = SCHEMA_SQL_PATH) -> None:
    """Ensure target database exists and execute DDL statements from sql/01_schema.sql."""
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema SQL file not found: {schema_path}")

    raw_sql = schema_path.read_text(encoding="utf-8")
    # Remove single-line SQL comments before splitting statements cleanly
    cleaned_lines = [
        line for line in raw_sql.splitlines() if not line.lstrip().startswith("--")
    ]
    statements = [
        stmt.strip()
        for stmt in "\n".join(cleaned_lines).split(";")
        if stmt.strip()
    ]

    # Bootstrap database creation if needed
    admin_engine = build_engine(cfg, include_database=False)
    try:
        with admin_engine.begin() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{cfg.database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
                )
            )
    finally:
        admin_engine.dispose()

    db_engine = build_engine(cfg, include_database=True)
    try:
        with db_engine.begin() as conn:
            for stmt in statements:
                upper = stmt.upper()
                if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                    continue
                conn.execute(text(stmt))
    finally:
        db_engine.dispose()


def prepare_dataframe(csv_path: Path = PROCESSED_CSV_PATH) -> pd.DataFrame:
    """Load cleaned CSV and normalize dates, booleans, and NULL representations."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Processed CSV not found: {csv_path}")

    df = pd.read_csv(csv_path, keep_default_na=True)
    df["hire_date"] = pd.to_datetime(df["hire_date"], format="%Y-%m-%d", errors="raise").dt.date

    bool_cols = ["resigned", "flag_implausible_hire_age", "flag_promo_at_zero_tenure"]
    for col in bool_cols:
        df[col] = df[col].astype(bool).astype(int)

    # Convert pandas NaN/NA to Python None for safe DB binding if any appear in future loads
    df = df.where(pd.notna(df), None)
    return df


def load_into_mysql(
    cfg: MySQLConfig,
    csv_path: Path = PROCESSED_CSV_PATH,
    chunk_size: int = 5000,
) -> dict[str, int]:
    """Idempotently load departments, job_roles, and employees into MySQL 8."""
    df = prepare_dataframe(csv_path)
    engine = build_engine(cfg, include_database=True)

    dept_upsert_sql = text(
        """
        INSERT INTO departments (department_name)
        VALUES (:department_name)
        ON DUPLICATE KEY UPDATE department_name = VALUES(department_name)
        """
    )
    role_upsert_sql = text(
        """
        INSERT INTO job_roles (job_title, base_monthly_salary)
        VALUES (:job_title, :base_monthly_salary)
        ON DUPLICATE KEY UPDATE base_monthly_salary = VALUES(base_monthly_salary)
        """
    )
    emp_upsert_sql = text(
        """
        INSERT INTO employees (
            employee_id, department_id, job_role_id, gender, age, education_level,
            hire_date, hire_year, years_at_company, resigned, performance_score,
            monthly_salary, work_hours_per_week, projects_handled, overtime_hours,
            sick_days, remote_work_frequency, team_size, training_hours, promotions,
            employee_satisfaction_score, implied_age_at_hire,
            flag_implausible_hire_age, flag_promo_at_zero_tenure
        ) VALUES (
            :employee_id, :department_id, :job_role_id, :gender, :age, :education_level,
            :hire_date, :hire_year, :years_at_company, :resigned, :performance_score,
            :monthly_salary, :work_hours_per_week, :projects_handled, :overtime_hours,
            :sick_days, :remote_work_frequency, :team_size, :training_hours, :promotions,
            :employee_satisfaction_score, :implied_age_at_hire,
            :flag_implausible_hire_age, :flag_promo_at_zero_tenure
        )
        ON DUPLICATE KEY UPDATE
            department_id = VALUES(department_id),
            job_role_id = VALUES(job_role_id),
            gender = VALUES(gender),
            age = VALUES(age),
            education_level = VALUES(education_level),
            hire_date = VALUES(hire_date),
            hire_year = VALUES(hire_year),
            years_at_company = VALUES(years_at_company),
            resigned = VALUES(resigned),
            performance_score = VALUES(performance_score),
            monthly_salary = VALUES(monthly_salary),
            work_hours_per_week = VALUES(work_hours_per_week),
            projects_handled = VALUES(projects_handled),
            overtime_hours = VALUES(overtime_hours),
            sick_days = VALUES(sick_days),
            remote_work_frequency = VALUES(remote_work_frequency),
            team_size = VALUES(team_size),
            training_hours = VALUES(training_hours),
            promotions = VALUES(promotions),
            employee_satisfaction_score = VALUES(employee_satisfaction_score),
            implied_age_at_hire = VALUES(implied_age_at_hire),
            flag_implausible_hire_age = VALUES(flag_implausible_hire_age),
            flag_promo_at_zero_tenure = VALUES(flag_promo_at_zero_tenure)
        """
    )

    try:
        with engine.begin() as conn:
            # 1. Upsert lookup dimensions
            dept_names = sorted(df["department"].dropna().unique().tolist())
            conn.execute(dept_upsert_sql, [{"department_name": d} for d in dept_names])

            role_names = sorted(df["job_title"].dropna().unique().tolist())
            role_payload = []
            for role in role_names:
                if role not in JOB_ROLE_BASE_SALARY:
                    raise ValueError(f"Unmapped job_title for base_monthly_salary: {role!r}")
                role_payload.append(
                    {"job_title": role, "base_monthly_salary": JOB_ROLE_BASE_SALARY[role]}
                )
            conn.execute(role_upsert_sql, role_payload)

            # 2. Fetch surrogate IDs
            dept_map = dict(
                conn.execute(text("SELECT department_name, department_id FROM departments")).all()
            )
            role_map = dict(
                conn.execute(text("SELECT job_title, job_role_id FROM job_roles")).all()
            )

            df_load = df.copy()
            df_load["department_id"] = df_load["department"].map(dept_map).astype(int)
            df_load["job_role_id"] = df_load["job_title"].map(role_map).astype(int)

            cols_to_bind = [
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
            records = df_load[cols_to_bind].to_dict(orient="records")

            # 3. Chunked idempotent upsert
            for start in range(0, len(records), chunk_size):
                conn.execute(emp_upsert_sql, records[start : start + chunk_size])

            # 4. Post-load count verification
            dept_count = int(conn.execute(text("SELECT COUNT(*) FROM departments")).scalar_one())
            role_count = int(conn.execute(text("SELECT COUNT(*) FROM job_roles")).scalar_one())
            emp_count = int(conn.execute(text("SELECT COUNT(*) FROM employees")).scalar_one())

        if emp_count != len(df):
            raise RuntimeError(
                f"Post-load count mismatch: expected {len(df)} rows, found {emp_count}."
            )

        return {
            "departments_count": dept_count,
            "job_roles_count": role_count,
            "employees_count": emp_count,
            "source_rows_processed": int(len(df)),
        }
    finally:
        engine.dispose()


def main() -> None:
    try:
        cfg = MySQLConfig.from_env()
        initialize_schema(cfg)
        counts = load_into_mysql(cfg)
        print(
            "MySQL load successful:",
            f"departments={counts['departments_count']},",
            f"job_roles={counts['job_roles_count']},",
            f"employees={counts['employees_count']}",
        )
    except (EnvironmentError, FileNotFoundError, ValueError, SQLAlchemyError, RuntimeError) as exc:
        print(f"ERROR during MySQL load: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
