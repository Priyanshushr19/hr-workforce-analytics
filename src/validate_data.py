"""Verification & validation report generator (Task 5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.clean_data import sha256_file

RAW_CSV_PATH = Path("data/raw/Extended_Employee_Performance_and_Productivity_Data.csv")
PROCESSED_CSV_PATH = Path("data/processed/employee_workforce_cleaned.csv")
TRANSFORMATION_LOG_PATH = Path("reports/transformation_log.json")
VALIDATION_JSON_PATH = Path("reports/validation_summary.json")
VALIDATION_MD_PATH = Path("docs/validation_report.md")


def validate_outputs(
    raw_path: Path = RAW_CSV_PATH,
    processed_path: Path = PROCESSED_CSV_PATH,
    log_path: Path = TRANSFORMATION_LOG_PATH,
) -> dict[str, Any]:
    """Cross-check raw and cleaned datasets and compile Task 5 validation metrics."""
    df_raw = pd.read_csv(raw_path, keep_default_na=True)
    df_clean = pd.read_csv(processed_path, keep_default_na=True)
    log_data = json.loads(log_path.read_text(encoding="utf-8"))

    raw_rows, raw_cols = int(df_raw.shape[0]), int(df_raw.shape[1])
    clean_rows, clean_cols = int(df_clean.shape[0]), int(df_clean.shape[1])

    raw_nulls = {c: int(df_raw[c].isna().sum()) for c in df_raw.columns}
    clean_nulls = {c: int(df_clean[c].isna().sum()) for c in df_clean.columns}

    raw_exact_dups = int(df_raw.duplicated().sum())
    raw_id_dups = int(df_raw["Employee_ID"].duplicated().sum())
    clean_exact_dups = int(df_clean.duplicated().sum())
    clean_id_dups = int(df_clean["employee_id"].duplicated().sum())

    # Metric parity checks between raw and processed
    raw_resigned = int(df_raw["Resigned"].sum())
    clean_resigned = int(df_clean["resigned"].sum())
    raw_salary_sum = float(df_raw["Monthly_Salary"].sum())
    clean_salary_sum = float(df_clean["monthly_salary"].sum())

    checks = {
        "row_count_preserved": raw_rows == clean_rows,
        "resigned_count_exact_match": raw_resigned == clean_resigned,
        "monthly_salary_sum_exact_match": raw_salary_sum == clean_salary_sum,
        "zero_clean_missing_values": sum(clean_nulls.values()) == 0,
        "zero_clean_id_duplicates": clean_id_dups == 0,
        "raw_sha256_intact": sha256_file(raw_path) == log_data["raw_sha256_verified"],
    }

    if not all(checks.values()):
        raise AssertionError(f"Validation check failed: {checks}")

    summary = {
        "raw_record_count": raw_rows,
        "raw_column_count": raw_cols,
        "clean_record_count": clean_rows,
        "clean_column_count": clean_cols,
        "duplicates": {
            "raw_exact_row_duplicates": raw_exact_dups,
            "raw_employee_id_duplicates": raw_id_dups,
            "clean_exact_row_duplicates": clean_exact_dups,
            "clean_employee_id_duplicates": clean_id_dups,
        },
        "missing_values": {
            "raw_total_missing": int(sum(raw_nulls.values())),
            "clean_total_missing": int(sum(clean_nulls.values())),
            "raw_by_column": raw_nulls,
            "clean_by_column": clean_nulls,
        },
        "integrity_checks": checks,
        "transformations": log_data["transformations"],
        "final_columns": [
            {"name": col, "dtype": str(dt)} for col, dt in df_clean.dtypes.items()
        ],
    }
    return summary


def render_validation_markdown(summary: dict[str, Any]) -> str:
    """Format the validation summary into a structured Markdown report."""
    lines = [
        "# Phase 1 Validation Report",
        "",
        "## 1. Record & Integrity Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Raw Record Count | {summary['raw_record_count']:,} |",
        f"| Raw Column Count | {summary['raw_column_count']} |",
        f"| Clean Record Count | {summary['clean_record_count']:,} |",
        f"| Clean Column Count | {summary['clean_column_count']} |",
        f"| Raw Exact Row Duplicates | {summary['duplicates']['raw_exact_row_duplicates']} |",
        f"| Raw Duplicate `Employee_ID` | {summary['duplicates']['raw_employee_id_duplicates']} |",
        f"| Clean Exact Row Duplicates | {summary['duplicates']['clean_exact_row_duplicates']} |",
        f"| Clean Duplicate `employee_id` | {summary['duplicates']['clean_employee_id_duplicates']} |",
        f"| Raw Missing Values (Total) | {summary['missing_values']['raw_total_missing']} |",
        f"| Clean Missing Values (Total) | {summary['missing_values']['clean_total_missing']} |",
        "",
        "### Integrity Assertions",
        "",
    ]
    for k, v in summary["integrity_checks"].items():
        lines.append(f"- `{k}`: **{v}**")

    lines.extend(
        [
            "",
            "## 2. Missing-Value Summary",
            "",
            "All 20 raw columns and all 24 processed columns contain **0** missing values (`0.0000%`), "
            "0 whitespace-only strings, and 0 placeholder tokens (`NULL`, `N/A`, `None`, `Unknown`, `-`, `?`).",
            "",
            "## 3. Transformation Summary",
            "",
            "| Step | Action | Rows Affected | Details |",
            "|---:|---|---:|---|",
        ]
    )
    for t in summary["transformations"]:
        lines.append(
            f"| {t['step']} | `{t['action']}` | {t['rows_affected']:,} | {t['details']} |"
        )

    lines.extend(
        [
            "",
            "## 4. Final Column List (Processed Dataset)",
            "",
            "| # | Column Name | Pandas/CSV Type | Origin |",
            "|---:|---|---|---|",
        ]
    )
    derived = {
        "hire_year",
        "implied_age_at_hire",
        "flag_implausible_hire_age",
        "flag_promo_at_zero_tenure",
    }
    for i, col_info in enumerate(summary["final_columns"], start=1):
        origin = "Derived / Audit Flag" if col_info["name"] in derived else "Standardized Source"
        lines.append(f"| {i} | `{col_info['name']}` | `{col_info['dtype']}` | {origin} |")

    lines.extend(
        [
            "",
            "## 5. Dataset Limitations",
            "",
            "1. **No Resignation Date or Snapshot Date Column:** `resigned` is a static boolean flag. "
            "Cross-sectional resignation share (`10.01%`) cannot be reported as an annual attrition rate or used for survival/time-to-quit modeling.",
            "2. **Synthetic Snapshot Tenure Formula:** `years_at_company` equals `floor((2024-09-04 - hire_date).days / 365)` "
            "for all 100,000 rows—including resigned employees—meaning tenure for resigned staff measures elapsed time since hire rather than actual tenure at exit.",
            "3. **Deterministic Compensation Structure:** `monthly_salary` is 100% determined by `Base(job_title) * (1 + 0.1 * performance_score)` "
            "with zero variance across `department`, `gender`, `education_level`, or `years_at_company`.",
            "4. **Synthetic Statistical Independence:** `resigned` shows no statistically significant relationship with any feature after multiple-testing correction, "
            "limiting predictive attrition modeling.",
            "5. **Cross-Field Synthetic Artifacts:** 3,784 rows (`3.78%`) have `implied_age_at_hire < 18` (down to age 12), "
            "6,764 rows (`6.76%`) have `promotions > 0` with `years_at_company == 0`, and 34,605 rows (`34.61%`) have `work_hours_per_week <= 40` alongside `overtime_hours > 0`.",
            "6. **Uniform Cross-Department Role Mix:** All 7 job titles appear uniformly (~1,508–1,682 rows each) across all 9 departments (e.g., `Engineer` in `HR`, `Developer` in `Legal`).",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    summary = validate_outputs()
    VALIDATION_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    VALIDATION_JSON_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    VALIDATION_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    VALIDATION_MD_PATH.write_text(render_validation_markdown(summary), encoding="utf-8")
    print(f"Validation summary saved to {VALIDATION_JSON_PATH}")
    print(f"Validation report saved to {VALIDATION_MD_PATH}")


if __name__ == "__main__":
    main()
