"""Reconcile MySQL 8 exported query KPIs against independent Pandas calculations (Task 5)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROCESSED_CSV_PATH = Path("data/processed/employee_workforce_cleaned.csv")
SQL_EXPORT_DIR = Path("data/exports/sql")
RECON_JSON_PATH = Path("reports/sql_reconciliation_summary.json")
RECON_MD_PATH = Path("docs/sql_reconciliation_report.md")


def compute_pandas_benchmarks(csv_path: Path = PROCESSED_CSV_PATH) -> dict[str, Any]:
    """Compute ground-truth KPIs directly from cleaned CSV using Pandas."""
    df = pd.read_csv(csv_path)

    overall_total = int(len(df))
    overall_resigned = int(df["resigned"].sum())
    overall_share_pct = round(overall_resigned * 100.0 / overall_total, 4)
    overall_avg_salary = round(float(df["monthly_salary"].mean()), 2)
    overall_median_salary = round(float(df["monthly_salary"].median()), 2)

    dept_grp = (
        df.groupby("department", as_index=False)
        .agg(
            headcount=("employee_id", "count"),
            resigned_count=("resigned", "sum"),
            mean_monthly_salary=("monthly_salary", "mean"),
        )
        .sort_values("department")
    )
    dept_grp["resignation_share_pct"] = (
        dept_grp["resigned_count"] * 100.0 / dept_grp["headcount"]
    ).round(4)
    dept_grp["mean_monthly_salary"] = dept_grp["mean_monthly_salary"].round(2)

    return {
        "overall": {
            "total_employees": overall_total,
            "resigned_employees": overall_resigned,
            "overall_resignation_share_pct": overall_share_pct,
            "avg_monthly_salary": overall_avg_salary,
            "median_monthly_salary": overall_median_salary,
        },
        "by_department": dept_grp.to_dict(orient="records"),
    }


def reconcile_sql_with_pandas(
    csv_path: Path = PROCESSED_CSV_PATH,
    export_dir: Path = SQL_EXPORT_DIR,
    sql_engine: str = "DuckDB (local runtime)",
) -> dict[str, Any]:
    """Verify MySQL CSV exports match Pandas benchmarks within strict floating tolerances."""
    required_exports = [
        export_dir / "q01_workforce_summary_totals.csv",
        export_dir / "q02_workforce_by_department.csv",
        export_dir / "q07_resignation_by_department.csv",
        export_dir / "q12_overall_salary_mean_and_median.csv",
        export_dir / "q16_compensation_by_department.csv",
    ]
    missing = [str(p) for p in required_exports if not p.exists()]
    if missing:
        raise FileNotFoundError(
            "Missing exported SQL CSV files required for reconciliation: " + ", ".join(missing)
        )

    pd_bench = compute_pandas_benchmarks(csv_path)

    q01 = pd.read_csv(export_dir / "q01_workforce_summary_totals.csv").iloc[0]
    q12 = pd.read_csv(export_dir / "q12_overall_salary_mean_and_median.csv").iloc[0]
    q02 = pd.read_csv(export_dir / "q02_workforce_by_department.csv")
    q07 = pd.read_csv(export_dir / "q07_resignation_by_department.csv")
    q16 = pd.read_csv(export_dir / "q16_compensation_by_department.csv")

    overall_checks = {
        "total_employees_match": int(q01["total_employees"]) == pd_bench["overall"]["total_employees"],
        "resigned_employees_match": int(q01["resigned_employees"]) == pd_bench["overall"]["resigned_employees"],
        "overall_resignation_share_match": bool(
            np.isclose(
                float(q01["overall_resignation_share_pct"]),
                pd_bench["overall"]["overall_resignation_share_pct"],
                atol=1e-4,
            )
        ),
        "avg_monthly_salary_match": bool(
            np.isclose(
                float(q01["avg_monthly_salary"]),
                pd_bench["overall"]["avg_monthly_salary"],
                atol=0.01,
            )
        ),
        "median_monthly_salary_match": bool(
            np.isclose(
                float(q12["median_monthly_salary"]),
                pd_bench["overall"]["median_monthly_salary"],
                atol=0.01,
            )
        ),
    }

    pd_dept = pd.DataFrame(pd_bench["by_department"]).rename(
        columns={
            "headcount": "headcount_pd",
            "resigned_count": "resigned_count_pd",
            "resignation_share_pct": "resignation_share_pct_pd",
            "mean_monthly_salary": "mean_monthly_salary_pd",
        }
    )
    q02_dept = q02[["department", "headcount"]].rename(columns={"headcount": "headcount_sql"})
    q07_dept = q07[["department", "resigned_count", "resignation_share_pct"]].rename(
        columns={
            "resigned_count": "resigned_count_sql",
            "resignation_share_pct": "resignation_share_pct_sql",
        }
    )
    q16_dept = q16[["department", "mean_monthly_salary"]].rename(
        columns={"mean_monthly_salary": "mean_monthly_salary_sql"}
    )
    merged_dept = (
        pd_dept.merge(q02_dept, on="department")
        .merge(q07_dept, on="department")
        .merge(q16_dept, on="department")
    )

    dept_comparisons = []
    all_dept_match = True
    for _, row in merged_dept.iterrows():
        hc_ok = int(row["headcount_pd"]) == int(row["headcount_sql"])
        res_ok = int(row["resigned_count_pd"]) == int(row["resigned_count_sql"])
        share_ok = bool(
            np.isclose(
                float(row["resignation_share_pct_pd"]),
                float(row["resignation_share_pct_sql"]),
                atol=1e-4,
            )
        )
        sal_ok = bool(
            np.isclose(
                float(row["mean_monthly_salary_pd"]),
                float(row["mean_monthly_salary_sql"]),
                atol=0.01,
            )
        )
        row_ok = hc_ok and res_ok and share_ok and sal_ok
        all_dept_match = all_dept_match and row_ok
        dept_comparisons.append(
            {
                "department": row["department"],
                "headcount_pd": int(row["headcount_pd"]),
                "headcount_sql": int(row["headcount_sql"]),
                "resigned_pd": int(row["resigned_count_pd"]),
                "resigned_sql": int(row["resigned_count_sql"]),
                "share_pct_pd": float(row["resignation_share_pct_pd"]),
                "share_pct_sql": float(row["resignation_share_pct_sql"]),
                "avg_salary_pd": float(row["mean_monthly_salary_pd"]),
                "avg_salary_sql": float(row["mean_monthly_salary_sql"]),
                "all_matched": row_ok,
            }
        )

    all_passed = all(overall_checks.values()) and all_dept_match
    summary = {
        "sql_engine": sql_engine,
        "all_checks_passed": all_passed,
        "overall_checks": overall_checks,
        "pandas_overall": pd_bench["overall"],
        "sql_overall": {
            "total_employees": int(q01["total_employees"]),
            "resigned_employees": int(q01["resigned_employees"]),
            "overall_resignation_share_pct": float(q01["overall_resignation_share_pct"]),
            "avg_monthly_salary": float(q01["avg_monthly_salary"]),
            "median_monthly_salary": float(q12["median_monthly_salary"]),
        },
        "department_reconciliation": dept_comparisons,
    }
    if not all_passed:
        raise AssertionError("SQL vs Pandas KPI reconciliation failed! Inspect summary.")
    return summary


def render_reconciliation_markdown(summary: dict[str, Any]) -> str:
    engine_label = summary.get("sql_engine", "SQL")
    lines = [
        "# Phase 2 SQL vs. Pandas KPI Reconciliation Report",
        "",
        f"**SQL Engine Executed:** {engine_label}",
        f"**Overall Reconciliation Status:** {'PASSED' if summary['all_checks_passed'] else 'FAILED'}",
        "",
        "## 1. Overall KPI Parity",
        "",
        f"| Metric | Pandas Ground Truth | {engine_label} Result | Match |",
        "|---|---:|---:|---|",
        f"| Total Employees | {summary['pandas_overall']['total_employees']:,} | {summary['sql_overall']['total_employees']:,} | {summary['overall_checks']['total_employees_match']} |",
        f"| Resigned Employees | {summary['pandas_overall']['resigned_employees']:,} | {summary['sql_overall']['resigned_employees']:,} | {summary['overall_checks']['resigned_employees_match']} |",
        f"| Overall Resignation Share (%) | {summary['pandas_overall']['overall_resignation_share_pct']} | {summary['sql_overall']['overall_resignation_share_pct']} | {summary['overall_checks']['overall_resignation_share_match']} |",
        f"| Mean Monthly Salary | {summary['pandas_overall']['avg_monthly_salary']:.2f} | {summary['sql_overall']['avg_monthly_salary']:.2f} | {summary['overall_checks']['avg_monthly_salary_match']} |",
        f"| Median Monthly Salary | {summary['pandas_overall']['median_monthly_salary']:.2f} | {summary['sql_overall']['median_monthly_salary']:.2f} | {summary['overall_checks']['median_monthly_salary_match']} |",
        "",
        "## 2. Department-Level Parity",
        "",
        "| Department | Headcount (PD / SQL) | Resigned (PD / SQL) | Share % (PD / SQL) | Mean Salary (PD / SQL) | Match |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for row in summary["department_reconciliation"]:
        lines.append(
            f"| {row['department']} | {row['headcount_pd']:,} / {row['headcount_sql']:,} | "
            f"{row['resigned_pd']:,} / {row['resigned_sql']:,} | "
            f"{row['share_pct_pd']:.4f} / {row['share_pct_sql']:.4f} | "
            f"{row['avg_salary_pd']:.2f} / {row['avg_salary_sql']:.2f} | {row['all_matched']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile exported SQL KPIs against Pandas.")
    parser.add_argument(
        "--engine",
        default="DuckDB 2.0.1 (local runtime)",
        help="Label of the SQL engine that generated data/exports/sql/*.csv",
    )
    args = parser.parse_args()
    try:
        summary = reconcile_sql_with_pandas(sql_engine=args.engine)
        RECON_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECON_JSON_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        RECON_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECON_MD_PATH.write_text(render_reconciliation_markdown(summary), encoding="utf-8")
        print(f"Reconciliation PASSED ({args.engine}). Reports written to {RECON_JSON_PATH} and {RECON_MD_PATH}.")
    except (FileNotFoundError, AssertionError) as exc:
        print(f"ERROR during reconciliation: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
