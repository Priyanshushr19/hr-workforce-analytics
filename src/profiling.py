"""Reproducible dataset profiling and business metric validation script (Tasks 1 & 2)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

RAW_CSV_PATH = Path("data/raw/Extended_Employee_Performance_and_Productivity_Data.csv")
REPORT_OUT_PATH = Path("reports/profiling_summary.json")

EXPECTED_SALARY_BASES = {
    "Technician": 3500,
    "Analyst": 4000,
    "Specialist": 4500,
    "Developer": 5000,
    "Consultant": 5500,
    "Engineer": 6000,
    "Manager": 6000,
}


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file without modifying it."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def profile_dataset(csv_path: Path = RAW_CSV_PATH) -> dict[str, Any]:
    """Run full empirical audit and business metric checks on the raw CSV."""
    df = pd.read_csv(csv_path, keep_default_na=True)
    hire_dt = pd.to_datetime(df["Hire_Date"])

    # Missing values & string hygiene
    missing_summary = {}
    for col in df.columns:
        cnt = int(df[col].isna().sum())
        missing_summary[col] = {"count": cnt, "pct": round(cnt / len(df) * 100, 4)}

    placeholder_tokens = {"null", "none", "nan", "na", "n/a", "unknown", "-", "?"}
    string_hygiene = {}
    for col in df.select_dtypes(include=["object", "string"]).columns:
        s = df[col].dropna().astype(str)
        string_hygiene[col] = {
            "leading_or_trailing_whitespace": int((s != s.str.strip()).sum()),
            "empty_strings": int((s.str.strip() == "").sum()),
            "placeholder_tokens": int(s.str.strip().str.lower().isin(placeholder_tokens).sum()),
        }

    # Duplicates
    exact_row_dups = int(df.duplicated().sum())
    emp_id_dups = int(df["Employee_ID"].duplicated().sum())

    # Numeric distributions & IQR outliers
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_summary: dict[str, Any] = {}
    for col in num_cols:
        s = df[col].dropna()
        q1, median, q3 = float(s.quantile(0.25)), float(s.median()), float(s.quantile(0.75))
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        numeric_summary[col] = {
            "mean": round(float(s.mean()), 4),
            "std": round(float(s.std(ddof=1)), 4),
            "min": float(s.min()),
            "q1": q1,
            "median": median,
            "q3": q3,
            "max": float(s.max()),
            "iqr_lower": round(lower, 4),
            "iqr_upper": round(upper, 4),
            "iqr_outliers_low": int((s < lower).sum()),
            "iqr_outliers_high": int((s > upper).sum()),
            "negative_count": int((s < 0).sum()),
            "zero_count": int((s == 0).sum()),
        }

    # Domain & consistency checks
    implied_hire_age = df["Age"] - df["Years_At_Company"]
    snapshot_ref = hire_dt.max() + pd.Timedelta(days=1)
    tenure_formula_matches = int(((snapshot_ref - hire_dt).dt.days // 365 == df["Years_At_Company"]).sum())
    predicted_salary = df["Job_Title"].map(EXPECTED_SALARY_BASES) * (1.0 + 0.1 * df["Performance_Score"])
    salary_formula_matches = int(np.isclose(df["Monthly_Salary"], predicted_salary).sum())

    consistency_checks = {
        "hire_date_min": str(hire_dt.min()),
        "hire_date_max": str(hire_dt.max()),
        "hire_date_unique_time_of_day": int(df["Hire_Date"].str.slice(11).nunique()),
        "hire_date_constant_time_suffix": str(df["Hire_Date"].str.slice(11).iloc[0]),
        "hire_date_unique_calendar_days": int(hire_dt.dt.date.nunique()),
        "inferred_snapshot_date": str(snapshot_ref),
        "tenure_formula_exact_matches": tenure_formula_matches,
        "salary_formula_exact_matches": salary_formula_matches,
        "implied_age_at_hire_min": int(implied_hire_age.min()),
        "implied_age_at_hire_lt_18_count": int((implied_hire_age < 18).sum()),
        "implied_age_at_hire_lt_16_count": int((implied_hire_age < 16).sum()),
        "phd_with_implied_hire_age_lt_24": int(
            ((df["Education_Level"] == "PhD") & (implied_hire_age < 24)).sum()
        ),
        "zero_tenure_with_promotions_gt_0": int(
            ((df["Years_At_Company"] == 0) & (df["Promotions"] > 0)).sum()
        ),
        "weekly_hours_le_40_with_overtime_gt_0": int(
            ((df["Work_Hours_Per_Week"] <= 40) & (df["Overtime_Hours"] > 0)).sum()
        ),
    }

    # Resignation metrics (Task 2 validation)
    resigned_count = int(df["Resigned"].sum())
    active_count = int((~df["Resigned"]).sum())
    overall_resignation_share_pct = round(resigned_count / len(df) * 100, 4)

    def grouped_resignation_table(col: str, frame: pd.DataFrame = df) -> list[dict[str, Any]]:
        grp = frame.groupby(col, observed=True)["Resigned"].agg(
            headcount="count", resigned_count="sum", resignation_share="mean"
        )
        grp["active_count"] = grp["headcount"] - grp["resigned_count"]
        grp["resignation_share_pct"] = (grp["resignation_share"] * 100).round(4)
        out = []
        for _, row in grp.reset_index().iterrows():
            val = int(row[col]) if pd.api.types.is_numeric_dtype(frame[col]) else row[col]
            out.append(
                {
                    col: str(val),
                    "headcount": int(row["headcount"]),
                    "active_count": int(row["active_count"]),
                    "resigned_count": int(row["resigned_count"]),
                    "resignation_share_pct": float(row["resignation_share_pct"]),
                }
            )
        return out

    # Chi-square tests for categorical/ordinal vs Resigned
    chi2_results = {}
    for col in [
        "Department",
        "Gender",
        "Job_Title",
        "Education_Level",
        "Performance_Score",
        "Remote_Work_Frequency",
        "Promotions",
        "Years_At_Company",
    ]:
        ct = pd.crosstab(df[col], df["Resigned"])
        chi2, p_val, dof, _ = stats.chi2_contingency(ct)
        chi2_results[col] = {
            "chi2": round(float(chi2), 4),
            "dof": int(dof),
            "p_value": round(float(p_val), 4),
        }

    # Numeric comparisons by Resigned
    resigned_numeric_comp = {}
    for col in [c for c in num_cols if c != "Employee_ID"]:
        g0 = df.loc[~df["Resigned"], col]
        g1 = df.loc[df["Resigned"], col]
        t_stat, p_val = stats.ttest_ind(g1, g0, equal_var=False)
        resigned_numeric_comp[col] = {
            "active_mean": round(float(g0.mean()), 4),
            "resigned_mean": round(float(g1.mean()), 4),
            "active_median": round(float(g0.median()), 4),
            "resigned_median": round(float(g1.median()), 4),
            "mean_diff_resigned_minus_active": round(float(g1.mean() - g0.mean()), 4),
            "welch_t": round(float(t_stat), 4),
            "p_value": round(float(p_val), 4),
        }

    # Salary comparisons
    salary_by_role = (
        df.groupby("Job_Title")["Monthly_Salary"]
        .agg(["count", "mean", "median", "min", "max", "std"])
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )
    salary_by_dept = (
        df.groupby("Department")["Monthly_Salary"]
        .agg(["count", "mean", "median", "std"])
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    # Hire year cohort table (cumulative resignation share, NOT annual attrition)
    df_cohort = df.assign(Hire_Year=hire_dt.dt.year)
    cohort_by_hire_year = grouped_resignation_table("Hire_Year", frame=df_cohort)

    return {
        "raw_file": str(csv_path),
        "raw_sha256": sha256_file(csv_path),
        "row_count": int(df.shape[0]),
        "column_count": int(df.shape[1]),
        "columns_and_dtypes": {col: str(dt) for col, dt in df.dtypes.items()},
        "missing_summary": missing_summary,
        "string_hygiene": string_hygiene,
        "exact_row_duplicates": exact_row_dups,
        "employee_id_duplicates": emp_id_dups,
        "numeric_summary": numeric_summary,
        "consistency_checks": consistency_checks,
        "resignation_metrics": {
            "total_records": int(len(df)),
            "active_count": active_count,
            "resigned_count": resigned_count,
            "overall_resignation_share_pct": overall_resignation_share_pct,
            "by_department": grouped_resignation_table("Department"),
            "by_job_title": grouped_resignation_table("Job_Title"),
            "by_hire_year": cohort_by_hire_year,
            "chi2_tests_vs_resigned": chi2_results,
            "numeric_comparisons_by_resigned": resigned_numeric_comp,
        },
        "salary_comparisons": {
            "by_job_title": salary_by_role,
            "by_department": salary_by_dept,
        },
    }


def main() -> None:
    REPORT_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary = profile_dataset()
    REPORT_OUT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Profiling summary written to {REPORT_OUT_PATH}")
    print(
        f"Rows={summary['row_count']}, Cols={summary['column_count']}, "
        f"Resigned={summary['resignation_metrics']['resigned_count']} "
        f"({summary['resignation_metrics']['overall_resignation_share_pct']}%)"
    )


if __name__ == "__main__":
    main()
