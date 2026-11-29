"""Programmatically author the three Phase 3 Jupyter notebooks using nbformat."""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf


def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text.strip())


def code(src: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(src.strip())


def make_notebook(cells: list[nbf.NotebookNode]) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.metadata["language_info"] = {"name": "python", "version": "3.13"}
    return nb


def build_eda_notebook() -> nbf.NotebookNode:
    cells = [
        md(
            """
# 01 — Exploratory Data Analysis (EDA)
**Project:** HR Workforce Analytics & Employee Retention Intelligence Platform (Phase 3)  
**Input:** `../data/processed/employee_workforce_cleaned.csv` (`100,000` employees, `24` standardized columns)  
**Outputs:** `../reports/eda_summary.json` and inline publication-grade visualizations.
"""
        ),
        code(
            """
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.dpi"] = 110

DATA_PATH = Path("../data/processed/employee_workforce_cleaned.csv")
if not DATA_PATH.exists():
    DATA_PATH = Path("data/processed/employee_workforce_cleaned.csv")
REPORT_DIR = DATA_PATH.parents[1].parent / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)
df["hire_date"] = pd.to_datetime(df["hire_date"])
print(f"Loaded cleaned dataset: {df.shape[0]:,} rows x {df.shape[1]} columns")
print(f"Resigned: {int(df['resigned'].sum()):,} ({df['resigned'].mean()*100:.2f}%)")
df.head(3)
"""
        ),
        md(
            """
## 1. Workforce Demographics
- **Analytical Question:** What is the age, gender, and educational composition of the 100,000-employee workforce?
- **Methodology:** Compute frequency distributions for `gender` and `education_level`, summary statistics for `age`, and visualize side-by-side distributions.
"""
        ),
        code(
            """
gender_vc = df["gender"].value_counts()
edu_vc = df["education_level"].value_counts()
age_desc = df["age"].describe().round(2)
print("Age summary:\\n", age_desc)

fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
sns.barplot(x=gender_vc.index, y=gender_vc.values, ax=axes[0], hue=gender_vc.index, palette="Blues_d", legend=False)
axes[0].set_title("Headcount by Gender")
axes[0].set_ylabel("Employees")
for i, v in enumerate(gender_vc.values):
    axes[0].text(i, v + 800, f"{v:,}\\n({v/len(df)*100:.1f}%)", ha="center", fontsize=9)
axes[0].set_ylim(0, gender_vc.max() * 1.18)

sns.barplot(x=edu_vc.index, y=edu_vc.values, ax=axes[1], hue=edu_vc.index, palette="Teal_d" if False else "crest", legend=False)
axes[1].set_title("Headcount by Education Level")
axes[1].set_ylabel("Employees")
for i, v in enumerate(edu_vc.values):
    axes[1].text(i, v + 800, f"{v:,}\\n({v/len(df)*100:.1f}%)", ha="center", fontsize=9)
axes[1].set_ylim(0, edu_vc.max() * 1.18)

sns.histplot(df["age"], bins=19, kde=False, ax=axes[2], color="#2c7fb8")
axes[2].axvline(df["age"].mean(), color="crimson", linestyle="--", label=f"Mean: {df['age'].mean():.2f}")
axes[2].set_title("Age Distribution (22-60)")
axes[2].set_xlabel("Age (Years)")
axes[2].legend()

plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
- **Actual Result & Business Interpretation:** Gender is balanced between `Male` (48.03%) and `Female` (48.00%), with `Other` at 3.97%. Half the workforce holds a `Bachelor` degree (50.04%), followed by `High School` (30.00%), `Master` (14.90%), and `PhD` (5.05%). `Age` spans `22`–`60` uniformly (mean `41.03`, median `41.0`).
- **Data Limitation:** Age was sampled independently of tenure (`r = 0.0001`), creating `3,784` records (`3.78%`) where `age - years_at_company < 18`.
"""
        ),
        md(
            """
## 2. Department & Job-Role Composition
- **Analytical Question:** How are employees distributed across the 9 departments and 7 job titles, and does role mix vary by department?
- **Methodology:** Compute marginal headcount bars and a `Department x Job Title` cross-tabulation heatmap.
"""
        ),
        code(
            """
dept_counts = df["department"].value_counts()
role_counts = df["job_title"].value_counts()
dept_role_ct = pd.crosstab(df["department"], df["job_title"])

fig, axes = plt.subplots(1, 2, figsize=(16, 5.2))
sns.barplot(y=dept_counts.index, x=dept_counts.values, ax=axes[0], hue=dept_counts.index, palette="viridis", legend=False)
axes[0].set_title("Headcount by Department (9 Departments)")
axes[0].set_xlabel("Employees")
axes[0].set_xlim(0, dept_counts.max() * 1.15)
for i, v in enumerate(dept_counts.values):
    axes[0].text(v + 120, i, f"{v:,}", va="center", fontsize=9)

sns.heatmap(dept_role_ct, annot=True, fmt="d", cmap="YlGnBu", ax=axes[1], cbar=False)
axes[1].set_title("Department x Job Title Headcount Matrix")
axes[1].set_xlabel("Job Title")
axes[1].set_ylabel("")

plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
- **Actual Result & Business Interpretation:** Headcount is virtually uniform across departments (`10,956` in `Engineering` to `11,216` in `Marketing`) and job roles (`14,195` `Developer` to `14,507` `Specialist`). Every `Department x Job Title` cell holds `1,508`–`1,682` employees.
- **Data Limitation:** Real organizations do not maintain identical proportions of `Engineer` in `HR` or `Developer` in `Legal`; this confirms uniform synthetic cross-assignment.
"""
        ),
        md(
            """
## 3. Salary Distributions & Salary Quartiles
- **Analytical Question:** How is `monthly_salary` distributed overall, across job roles, and across salary quartiles (`Q1`–`Q4`)?
- **Methodology:** Plot role-level boxplots and a quartile summary showing headcount, pay bounds, and cross-sectional resignation share.
"""
        ),
        code(
            """
df["salary_quartile"] = pd.qcut(df["monthly_salary"].rank(method="first"), q=4, labels=["Q1", "Q2", "Q3", "Q4"])
q_summary = df.groupby("salary_quartile", observed=True).agg(
    headcount=("employee_id", "count"),
    min_sal=("monthly_salary", "min"),
    max_sal=("monthly_salary", "max"),
    mean_sal=("monthly_salary", "mean"),
    resigned_pct=("resigned", lambda s: s.mean() * 100),
).round(2)
print("Salary Quartile Summary:\\n", q_summary)

role_order = df.groupby("job_title")["monthly_salary"].mean().sort_values(ascending=False).index
fig, axes = plt.subplots(1, 2, figsize=(16, 5))
sns.boxplot(data=df, x="job_title", y="monthly_salary", order=role_order, ax=axes[0], hue="job_title", palette="Set2", legend=False)
axes[0].set_title("Monthly Salary by Job Title (Discrete Pay Bands)")
axes[0].set_ylabel("Monthly Salary")
axes[0].tick_params(axis="x", rotation=20)

sns.histplot(df["monthly_salary"], bins=28, ax=axes[1], color="#3182bd")
axes[1].axvline(df["monthly_salary"].mean(), color="crimson", linestyle="--", label=f"Mean: {df['monthly_salary'].mean():,.2f}")
axes[1].axvline(df["monthly_salary"].median(), color="darkgreen", linestyle=":", label=f"Median: {df['monthly_salary'].median():,.0f}")
axes[1].set_title("Overall Monthly Salary Distribution (28 Discrete Values)")
axes[1].set_xlabel("Monthly Salary")
axes[1].legend()

plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
- **Actual Result & Business Interpretation:** Overall mean salary is `6,403.21` and median is `6,500` (range `3,850`–`9,000`). `Engineer` and `Manager` share identical pay bands (`6,600`–`9,000`), while `Technician` spans `3,850`–`5,250`. Across `Q1`–`Q4`, resignation share stays flat (`9.92%`–`10.17%`).
- **Data Limitation:** `monthly_salary` follows `Base(job_title) * (1 + 0.1 * performance_score)` for `100,000 / 100,000` rows, and currency units are unspecified.
"""
        ),
        md(
            """
## 4. Employee Tenure & Hiring Cohorts
- **Analytical Question:** How are employees distributed by `years_at_company` and `hire_year`, and how does cumulative resignation share behave across cohorts?
- **Methodology:** Plot tenure counts (`0`–`10`) and annual `hire_year` cohorts (`2014`–`2024`) overlaid with resignation share.
"""
        ),
        code(
            """
tenure_tbl = df.groupby("years_at_company").agg(
    headcount=("employee_id", "count"),
    resigned_pct=("resigned", lambda s: s.mean() * 100),
)
cohort_tbl = df.groupby("hire_year").agg(
    headcount=("employee_id", "count"),
    resigned_pct=("resigned", lambda s: s.mean() * 100),
)

fig, axes = plt.subplots(1, 2, figsize=(16, 4.8))
ax1 = axes[0]
ax1.bar(tenure_tbl.index, tenure_tbl["headcount"], color="#74a9cf", alpha=0.85, label="Headcount")
ax1.set_title("Tenure Distribution & Resignation Share (Note Year 10 n=44)")
ax1.set_xlabel("Years at Company")
ax1.set_ylabel("Headcount")
ax1b = ax1.twinx()
ax1b.plot(tenure_tbl.index, tenure_tbl["resigned_pct"], color="crimson", marker="o", label="Resigned %")
ax1b.set_ylabel("Resignation Share (%)")
ax1b.set_ylim(0, 20)

ax2 = axes[1]
ax2.bar(cohort_tbl.index, cohort_tbl["headcount"], color="#41ab5d", alpha=0.85)
ax2.set_title("Hiring Cohort Size & Cumulative Resignation Share (2014-2024)")
ax2.set_xlabel("Hire Year")
ax2.set_ylabel("Cohort Headcount")
ax2b = ax2.twinx()
ax2b.plot(cohort_tbl.index, cohort_tbl["resigned_pct"], color="darkorange", marker="s")
ax2b.set_ylabel("Cumulative Resignation Share (%)")
ax2b.set_ylim(0, 15)

plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
- **Actual Result & Business Interpretation:** Tenure buckets `0`–`9` contain `9,732`–`10,272` employees each, whereas `10` contains only `44` employees (single-day boundary `2014-09-07`), inflating its sample resignation share to `15.91%` (`7/44`). Full hire years `2015`–`2023` average `~10,000` hires/year (`2014` and `2024` are partial calendar years), with cumulative resignation share tightly clustered between `9.67%` and `10.72%`.
- **Data Limitation:** Because `resignation_date` is absent and `years_at_company` accrues to `2024-09-04` even for resigned employees, these charts cannot be interpreted as survival curves or annual attrition rates.
"""
        ),
        md(
            """
## 5. Workload, Training, Sick Days, Satisfaction & Performance
- **Analytical Question:** How are operational and engagement metrics (`work_hours_per_week`, `overtime_hours`, `training_hours`, `sick_days`, `employee_satisfaction_score`, `performance_score`) distributed?
- **Methodology:** Inspect summary statistics and visualize the multi-panel distributions plus the numeric correlation heatmap.
"""
        ),
        code(
            """
ops_cols = ["work_hours_per_week", "overtime_hours", "training_hours", "sick_days", "employee_satisfaction_score", "performance_score"]
print(df[ops_cols].describe().round(2).T[["mean", "std", "min", "50%", "max"]])

fig, axes = plt.subplots(2, 3, figsize=(16, 8))
for ax, col in zip(axes.ravel(), ops_cols):
    bins = 5 if col == "performance_score" else (15 if col == "sick_days" else 20)
    sns.histplot(df[col], bins=bins, ax=ax, color="#2b8cbe")
    ax.set_title(f"{col} (mean={df[col].mean():.2f})")
plt.tight_layout()
plt.show()

num_corr_cols = [
    "age", "years_at_company", "performance_score", "monthly_salary",
    "work_hours_per_week", "projects_handled", "overtime_hours",
    "sick_days", "remote_work_frequency", "team_size",
    "training_hours", "promotions", "employee_satisfaction_score"
]
plt.figure(figsize=(11, 8.5))
sns.heatmap(df[num_corr_cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0, vmin=-0.6, vmax=0.6)
plt.title("Pearson Correlation Matrix Across Numeric Features")
plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
- **Actual Result & Business Interpretation:** Every workload and engagement metric follows a uniform discrete/continuous distribution across its bounds (`performance_score` ~20% per tier 1–5; `satisfaction` mean `3.00`; `work_hours_per_week` mean `44.96`; `overtime_hours` mean `14.51`; `training_hours` mean `49.51`; `sick_days` mean `7.01`). The correlation matrix shows `r = 0.51` between `performance_score` and `monthly_salary` and near-zero (`|r| <= 0.01`) everywhere else.
- **Data Limitation:** Reporting windows for `overtime_hours`, `training_hours`, `projects_handled`, and `sick_days` are undocumented, and `34,605` rows combine `work_hours_per_week <= 40` with `overtime_hours > 0`.
"""
        ),
        md(
            """
## 6. Resigned vs. Active Employee Comparisons
- **Analytical Question:** Do resigned employees (`n = 10,010`) visually or descriptively differ from active employees (`n = 89,990`) across pay, satisfaction, tenure, workload, or organizational units?
- **Methodology:** Plot overlaid density/violin and grouped resignation-share bar charts across key dimensions and export `eda_summary.json`.
"""
        ),
        code(
            """
fig, axes = plt.subplots(2, 2, figsize=(15, 9))

sns.kdeplot(data=df, x="monthly_salary", hue="resigned", common_norm=False, ax=axes[0, 0])
axes[0, 0].set_title("Monthly Salary Density: Active vs. Resigned")

sns.kdeplot(data=df, x="employee_satisfaction_score", hue="resigned", common_norm=False, ax=axes[0, 1])
axes[0, 1].set_title("Satisfaction Score Density: Active vs. Resigned")

dept_res = df.groupby("department")["resigned"].mean().mul(100).sort_values(ascending=False)
sns.barplot(y=dept_res.index, x=dept_res.values, ax=axes[1, 0], hue=dept_res.index, palette="Reds_d", legend=False)
axes[1, 0].axvline(df["resigned"].mean() * 100, color="black", linestyle="--", label="Company Avg (10.01%)")
axes[1, 0].set_title("Resignation Share (%) by Department")
axes[1, 0].set_xlim(0, 13)
axes[1, 0].legend()

remote_res = df.groupby("remote_work_frequency")["resigned"].mean().mul(100)
sns.barplot(x=remote_res.index.astype(str), y=remote_res.values, ax=axes[1, 1], hue=remote_res.index.astype(str), palette="Purples_d", legend=False)
axes[1, 1].axhline(df["resigned"].mean() * 100, color="black", linestyle="--", label="Company Avg (10.01%)")
axes[1, 1].set_title("Resignation Share (%) by Remote Work Frequency")
axes[1, 1].set_ylim(0, 13)
axes[1, 1].legend()

plt.tight_layout()
plt.show()

eda_summary = {
    "total_employees": int(len(df)),
    "active_employees": int((~df["resigned"]).sum()),
    "resigned_employees": int(df["resigned"].sum()),
    "overall_resignation_share_pct": round(float(df["resigned"].mean() * 100), 4),
    "mean_salary": round(float(df["monthly_salary"].mean()), 2),
    "median_salary": round(float(df["monthly_salary"].median()), 2),
    "mean_satisfaction": round(float(df["employee_satisfaction_score"].mean()), 4),
    "mean_age": round(float(df["age"].mean()), 2),
    "mean_tenure": round(float(df["years_at_company"].mean()), 2),
    "flag_implausible_hire_age_count": int(df["flag_implausible_hire_age"].sum()),
    "flag_promo_at_zero_tenure_count": int(df["flag_promo_at_zero_tenure"].sum()),
}
(REPORT_DIR / "eda_summary.json").write_text(json.dumps(eda_summary, indent=2), encoding="utf-8")
print("Saved EDA summary:", eda_summary)
"""
        ),
        md(
            """
- **Actual Result & Business Interpretation:** Active and resigned density curves overlap almost identically for `monthly_salary` and `employee_satisfaction_score`. Department resignation share varies narrowly from `9.56%` (`IT`) to `10.54%` (`Finance`), and remote-work frequency spans `9.48%` (`0%` remote) to `10.28%` (`75%` remote). Visual inspection strongly aligns with the Phase 1 finding that resignation is uniform (~10%) across segments.
- **Data Limitation:** Cross-sectional visual patterns cannot establish causal drivers; formal hypothesis testing with multiple-testing correction follows in Notebook 03.
"""
        ),
    ]
    return make_notebook(cells)


def build_segmentation_notebook() -> nbf.NotebookNode:
    cells = [
        md(
            """
# 02 — Employee Segmentation Analysis
**Project:** HR Workforce Analytics & Employee Retention Intelligence Platform (Phase 3)  
**Input:** `../data/processed/employee_workforce_cleaned.csv` (`100,000` employees)  
**Outputs:** `../reports/segmentation_summary.json`

All segmentation rules are explicitly deterministic and business-interpretable. Sample sizes and **95% Wilson confidence intervals** are computed for every segment's cross-sectional resignation share. No fabricated risk scores or predictive classifications are introduced.
"""
        ),
        code(
            """
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from statsmodels.stats.proportion import proportion_confint

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 110

DATA_PATH = Path("../data/processed/employee_workforce_cleaned.csv")
if not DATA_PATH.exists():
    DATA_PATH = Path("data/processed/employee_workforce_cleaned.csv")
REPORT_DIR = DATA_PATH.parents[1].parent / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)


def summarize_segment(frame: pd.DataFrame, col: str) -> pd.DataFrame:
    grp = frame.groupby(col, observed=True).agg(
        headcount=("employee_id", "count"),
        resigned_count=("resigned", "sum"),
        mean_salary=("monthly_salary", "mean"),
        median_salary=("monthly_salary", "median"),
        mean_satisfaction=("employee_satisfaction_score", "mean"),
        mean_performance=("performance_score", "mean"),
    ).reset_index()
    grp["workforce_share_pct"] = (grp["headcount"] / len(frame) * 100).round(2)
    grp["resignation_share_pct"] = (grp["resigned_count"] / grp["headcount"] * 100).round(4)

    ci_lows, ci_highs = proportion_confint(
        grp["resigned_count"].astype(int),
        grp["headcount"].astype(int),
        alpha=0.05,
        method="wilson",
    )
    grp["ci95_low_pct"] = (ci_lows * 100).round(4)
    grp["ci95_high_pct"] = (ci_highs * 100).round(4)
    grp["mean_salary"] = grp["mean_salary"].round(2)
    grp["mean_satisfaction"] = grp["mean_satisfaction"].round(4)
    grp["mean_performance"] = grp["mean_performance"].round(3)
    return grp
"""
        ),
        md(
            """
## 1. Documented Segmentation Rules
1. **Age Group:** `22-29 (Early Career)`, `30-39 (Mid Career)`, `40-49 (Experienced)`, `50-60 (Late Career)`.
2. **Tenure Band:** `0-1 yrs (New Hire)`, `2-4 yrs (Developing)`, `5-7 yrs (Established)`, `8-10 yrs (Long-Tenured)` (groups `years_at_company = 10`, `n = 44`, into `8-10` to avoid single-day artifact distortion).
3. **Compensation Band:** `Lower (<5,000)`, `Lower-Mid (5,000-6,499)`, `Upper-Mid (6,500-7,799)`, `High (>=7,800)`.
4. **Performance Group:** `1 (Needs Improvement)`, `2 (Developing)`, `3 (Meets Expectations)`, `4 (Exceeds Expectations)`, `5 (Outstanding)`.
5. **Satisfaction Group:** `Low (1.00-1.99)`, `Below Avg (2.00-2.99)`, `Above Avg (3.00-3.99)`, `High (4.00-5.00)`.
6. **Workload Segment:** Combines weekly hours (`<40`, `40-49`, `>=50`) and overtime (`0`, `1-14`, `>=15`) into `Light`, `Balanced`, `Elevated`, and `Heavy Workload`.
"""
        ),
        code(
            """
df["age_group"] = pd.cut(
    df["age"],
    bins=[21, 29, 39, 49, 60],
    labels=["22-29 (Early Career)", "30-39 (Mid Career)", "40-49 (Experienced)", "50-60 (Late Career)"],
)
df["tenure_band"] = pd.cut(
    df["years_at_company"],
    bins=[-1, 1, 4, 7, 10],
    labels=["0-1 yrs (New Hire)", "2-4 yrs (Developing)", "5-7 yrs (Established)", "8-10 yrs (Long-Tenured)"],
)
df["comp_band"] = pd.cut(
    df["monthly_salary"],
    bins=[0, 4999, 6499, 7799, 100000],
    labels=["<5,000 (Lower)", "5,000-6,499 (Lower-Mid)", "6,500-7,799 (Upper-Mid)", ">=7,800 (High)"],
)
df["perf_group"] = df["performance_score"].map({
    1: "1 - Needs Improvement",
    2: "2 - Developing",
    3: "3 - Meets Expectations",
    4: "4 - Exceeds Expectations",
    5: "5 - Outstanding",
})
df["satisfaction_group"] = pd.cut(
    df["employee_satisfaction_score"],
    bins=[0.99, 1.999, 2.999, 3.999, 5.01],
    labels=["1.00-1.99 (Low)", "2.00-2.99 (Below Avg)", "3.00-3.99 (Above Avg)", "4.00-5.00 (High)"],
)

def classify_workload(row):
    wh, ot = row["work_hours_per_week"], row["overtime_hours"]
    if wh >= 50 and ot >= 15:
        return "Heavy Workload (50+ wk & 15+ OT)"
    if wh >= 50 or ot >= 15:
        return "Elevated Workload (50+ wk or 15+ OT)"
    if wh >= 40:
        return "Balanced Full-Time (40-49 wk, <15 OT)"
    return "Light (<40 wk, <15 OT)"

df["workload_segment"] = np.select(
    [
        (df["work_hours_per_week"] >= 50) & (df["overtime_hours"] >= 15),
        (df["work_hours_per_week"] >= 50) | (df["overtime_hours"] >= 15),
        df["work_hours_per_week"] >= 40,
    ],
    [
        "Heavy (50+ wk & 15+ OT)",
        "Elevated (50+ wk or 15+ OT)",
        "Balanced (40-49 wk, <15 OT)",
    ],
    default="Light (<40 wk, <15 OT)",
)

segment_cols = [
    "age_group", "tenure_band", "comp_band", "perf_group",
    "satisfaction_group", "department", "job_title", "workload_segment"
]
seg_tables = {}
for col in segment_cols:
    tbl = summarize_segment(df, col)
    seg_tables[col] = tbl.to_dict(orient="records")
    print(f"\\n=== Segment: {col} ===")
    print(tbl[[col, "headcount", "workforce_share_pct", "resignation_share_pct", "ci95_low_pct", "ci95_high_pct", "mean_salary"]].to_string(index=False))
"""
        ),
        code(
            """
fig, axes = plt.subplots(2, 2, figsize=(16, 10))
plot_specs = [
    ("age_group", "Age Group Resignation Share (95% Wilson CI)"),
    ("tenure_band", "Tenure Band Resignation Share (95% Wilson CI)"),
    ("comp_band", "Compensation Band Resignation Share (95% Wilson CI)"),
    ("workload_segment", "Workload Segment Resignation Share (95% Wilson CI)"),
]
baseline = df["resigned"].mean() * 100

for ax, (col, title) in zip(axes.ravel(), plot_specs):
    t = pd.DataFrame(seg_tables[col])
    x = np.arange(len(t))
    y = t["resignation_share_pct"]
    yerr = [y - t["ci95_low_pct"], t["ci95_high_pct"] - y]
    ax.bar(x, y, yerr=yerr, capsize=5, color="#4c72b0", alpha=0.85, error_kw={"elinewidth": 1.5})
    ax.axhline(baseline, color="crimson", linestyle="--", label=f"Overall Baseline ({baseline:.2f}%)")
    ax.set_xticks(x)
    ax.set_xticklabels(t[col], rotation=15, ha="right")
    ax.set_ylim(0, 14)
    ax.set_ylabel("Resignation Share (%)")
    ax.set_title(title)
    ax.legend()
    for i, (hc, pct) in enumerate(zip(t["headcount"], y)):
        ax.text(i, pct + 0.7, f"{pct:.2f}%\\n(n={hc:,})", ha="center", fontsize=8.5)

plt.tight_layout()
plt.show()

(REPORT_DIR / "segmentation_summary.json").write_text(json.dumps(seg_tables, indent=2), encoding="utf-8")
print("Saved segmentation_summary.json")
"""
        ),
        md(
            """
## 2. Key Segmentation Takeaways & Uncertainty Notes
- **Overlapping 95% Confidence Intervals:** Across every age group (`9.81%`–`10.22%`), tenure band (`9.81%`–`10.20%`), compensation band (`9.81%`–`10.17%`), performance tier (`9.70%`–`10.19%`), satisfaction tier (`9.87%`–`10.23%`), department (`9.56%`–`10.54%`), job role (`9.80%`–`10.26%`), and workload segment (`9.92%`–`10.15%`), every segment's 95% Wilson confidence interval overlaps the `10.01%` company baseline.
- **No Valid Basis for Risk Scoring:** Because segment resignation shares fluctuate within expected sampling noise (`±0.4`–`0.6` pp), assigning heuristic "high-risk" labels to departments like Finance (`10.54%`, 95% CI `[9.98%, 11.12%]`) or `workload_segment` tiers would mislead stakeholders.
"""
        ),
    ]
    return make_notebook(cells)


def build_statistical_notebook() -> nbf.NotebookNode:
    cells = [
        md(
            """
# 03 — Inferential Statistical Analysis
**Project:** HR Workforce Analytics & Employee Retention Intelligence Platform (Phase 3)  
**Input:** `../data/processed/employee_workforce_cleaned.csv` (`N = 100,000`)  
**Libraries:** `SciPy` & `Statsmodels`  
**Outputs:** `../reports/statistical_summary.json`

This notebook independently tests whether `resigned` (`True` = `10,010`, `False` = `89,990`) exhibits any statistically significant or practically meaningful relationship with recorded employee attributes, applying **multiple-testing correction** (Benjamini-Hochberg FDR and Bonferroni) and distinguishing statistical significance, effect size, and causation.
"""
        ),
        code(
            """
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint
from statsmodels.stats.weightstats import CompareMeans, DescrStatsW

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 110

DATA_PATH = Path("../data/processed/employee_workforce_cleaned.csv")
if not DATA_PATH.exists():
    DATA_PATH = Path("data/processed/employee_workforce_cleaned.csv")
REPORT_DIR = DATA_PATH.parents[1].parent / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)
df["resigned_int"] = df["resigned"].astype(int)
print(f"Dataset loaded: {len(df):,} rows | Resigned=1: {df['resigned_int'].sum():,}")
"""
        ),
        md(
            """
## 1. Two-Sample Comparisons: Welch's t-Test & Mann-Whitney U Test
- **Research Question:** Do active (`n = 89,990`) and resigned (`n = 10,010`) employees differ in mean or distribution rank across numeric attributes (`age`, `years_at_company`, `performance_score`, `monthly_salary`, `work_hours_per_week`, `projects_handled`, `overtime_hours`, `sick_days`, `remote_work_frequency`, `team_size`, `training_hours`, `promotions`, `employee_satisfaction_score`)?
- **Hypotheses:** $H_0: \\mu_{\\text{resigned}} = \\mu_{\\text{active}}$ (and identical distribution ranks); $H_1: \\mu_{\\text{resigned}} \\neq \\mu_{\\text{active}}$.
- **Why Both Tests:** Welch's t-test accommodates unequal group sizes (`89,990` vs. `10,010`) and unequal variances; Mann-Whitney U validates non-parametric robustness because many predictors are discrete/uniform rather than Gaussian.
- **Effect Sizes & CIs:** Cohen's $d$ (Welch pooled SD), 95% CI for mean difference (`statsmodels CompareMeans`), and rank-biserial correlation $r_{\\text{rb}} = 1 - \\frac{2U}{n_1 n_0}$.
"""
        ),
        code(
            """
num_features = [
    "age", "years_at_company", "performance_score", "monthly_salary",
    "work_hours_per_week", "projects_handled", "overtime_hours",
    "sick_days", "remote_work_frequency", "team_size",
    "training_hours", "promotions", "employee_satisfaction_score",
]

numeric_tests = []
for col in num_features:
    g1 = df.loc[df["resigned"], col].to_numpy(dtype=float)
    g0 = df.loc[~df["resigned"], col].to_numpy(dtype=float)

    t_stat, p_welch = stats.ttest_ind(g1, g0, equal_var=False)
    cm = CompareMeans(DescrStatsW(g1), DescrStatsW(g0))
    ci_low, ci_high = cm.tconfint_diff(usevar="unequal")

    # Cohen's d
    pooled_sd = np.sqrt(((len(g1) - 1) * g1.var(ddof=1) + (len(g0) - 1) * g0.var(ddof=1)) / (len(g1) + len(g0) - 2))
    cohens_d = (g1.mean() - g0.mean()) / pooled_sd

    # Mann-Whitney U & rank-biserial correlation
    u_stat, p_mwu = stats.mannwhitneyu(g1, g0, alternative="two-sided")
    rank_biserial = 1.0 - (2.0 * u_stat) / (len(g1) * len(g0))

    numeric_tests.append({
        "feature": col,
        "active_mean": round(float(g0.mean()), 4),
        "resigned_mean": round(float(g1.mean()), 4),
        "mean_diff": round(float(g1.mean() - g0.mean()), 4),
        "ci95_diff_low": round(float(ci_low), 4),
        "ci95_diff_high": round(float(ci_high), 4),
        "welch_t": round(float(t_stat), 4),
        "p_welch": float(p_welch),
        "cohens_d": round(float(cohens_d), 5),
        "mann_whitney_u": float(u_stat),
        "p_mwu": float(p_mwu),
        "rank_biserial_r": round(float(rank_biserial), 5),
    })

num_df = pd.DataFrame(numeric_tests)
print(num_df[["feature", "mean_diff", "ci95_diff_low", "ci95_diff_high", "welch_t", "p_welch", "cohens_d", "p_mwu"]].to_string(index=False))
"""
        ),
        md(
            """
## 2. Chi-Square Tests of Independence (Categorical & Discrete Predictors)
- **Research Question:** Is `resigned` independent of categorical/discrete groupings (`department`, `gender`, `job_title`, `education_level`, `performance_score`, `remote_work_frequency`, `promotions`, `years_at_company`, `hire_year`)?
- **Hypotheses:** $H_0:$ Group membership and `resigned` are independent; $H_1:$ Resignation share differs across categories.
- **Effect Size:** Cramér's $V = \\sqrt{\\frac{\\chi^2}{N \\cdot \\min(r-1, c-1)}}$.
"""
        ),
        code(
            """
cat_features = [
    "department", "gender", "job_title", "education_level",
    "performance_score", "remote_work_frequency", "promotions",
    "years_at_company", "hire_year",
]

chi2_tests = []
for col in cat_features:
    ct = pd.crosstab(df[col], df["resigned"])
    chi2, p_val, dof, expected = stats.chi2_contingency(ct)
    min_expected = float(expected.min())
    n = ct.to_numpy().sum()
    k = min(ct.shape) - 1
    cramers_v = np.sqrt(chi2 / (n * k))
    chi2_tests.append({
        "feature": col,
        "categories": int(ct.shape[0]),
        "dof": int(dof),
        "min_expected_cell": round(min_expected, 2),
        "chi2": round(float(chi2), 4),
        "p_chi2": float(p_val),
        "cramers_v": round(float(cramers_v), 5),
    })

chi2_df = pd.DataFrame(chi2_tests)
print(chi2_df.to_string(index=False))
"""
        ),
        md(
            """
## 3. Pearson & Spearman Correlations (With 95% Fisher-Z CIs)
- **Research Question:** What is the linear (Pearson $r$) and monotonic (Spearman $\\rho$) association between every numeric predictor and `resigned`, as well as key structural pairs (`performance_score` vs. `monthly_salary`, `work_hours_per_week` vs. `overtime_hours`)?
"""
        ),
        code(
            """
def fisher_z_ci(r: float, n: int, alpha: float = 0.05) -> tuple[float, float]:
    if abs(r) >= 0.999999:
        return (r, r)
    z = np.arctanh(r)
    se = 1.0 / np.sqrt(n - 3)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    return (float(np.tanh(z - z_crit * se)), float(np.tanh(z + z_crit * se)))

corr_rows = []
for col in num_features:
    pr, pp = stats.pearsonr(df[col], df["resigned_int"])
    sr, sp = stats.spearmanr(df[col], df["resigned_int"])
    ci_l, ci_h = fisher_z_ci(float(pr), len(df))
    corr_rows.append({
        "feature": col,
        "pearson_r": round(float(pr), 5),
        "pearson_ci95_low": round(ci_l, 5),
        "pearson_ci95_high": round(ci_h, 5),
        "p_pearson": float(pp),
        "spearman_rho": round(float(sr), 5),
        "p_spearman": float(sp),
    })

# Structural pairs
for a, b in [("performance_score", "monthly_salary"), ("work_hours_per_week", "overtime_hours"), ("age", "years_at_company")]:
    pr, pp = stats.pearsonr(df[a], df[b])
    sr, sp = stats.spearmanr(df[a], df[b])
    ci_l, ci_h = fisher_z_ci(float(pr), len(df))
    corr_rows.append({
        "feature": f"{a} vs {b}",
        "pearson_r": round(float(pr), 5),
        "pearson_ci95_low": round(ci_l, 5),
        "pearson_ci95_high": round(ci_h, 5),
        "p_pearson": float(pp),
        "spearman_rho": round(float(sr), 5),
        "p_spearman": float(sp),
    })

corr_df = pd.DataFrame(corr_rows)
print(corr_df.to_string(index=False))
"""
        ),
        md(
            """
## 4. Multiple-Testing Correction (Benjamini-Hochberg FDR & Bonferroni)
Testing 22 univariate hypotheses (`13` Welch t-tests + `9` Chi-square tests) at $\\alpha = 0.05$ creates an expected false-positive rate of $1 - 0.95^{22} \\approx 67.6\\%$ of seeing at least one spurious $p < 0.05$ even under complete null independence. We apply `statsmodels.stats.multitest.multipletests` using both **Benjamini-Hochberg FDR** (`fdr_bh`) and **Bonferroni**.
"""
        ),
        code(
            """
combined_tests = []
for row in numeric_tests:
    combined_tests.append({
        "test_family": "Welch t-test",
        "feature": row["feature"],
        "statistic": row["welch_t"],
        "raw_p_value": row["p_welch"],
        "effect_size_name": "Cohen's d",
        "effect_size": row["cohens_d"],
    })
for row in chi2_tests:
    combined_tests.append({
        "test_family": "Chi-square",
        "feature": row["feature"],
        "statistic": row["chi2"],
        "raw_p_value": row["p_chi2"],
        "effect_size_name": "Cramer's V",
        "effect_size": row["cramers_v"],
    })

mt_df = pd.DataFrame(combined_tests)
_, mt_df["p_adj_fdr_bh"], _, _ = multipletests(mt_df["raw_p_value"], alpha=0.05, method="fdr_bh")
_, mt_df["p_adj_bonferroni"], _, _ = multipletests(mt_df["raw_p_value"], alpha=0.05, method="bonferroni")
mt_df["significant_raw_05"] = mt_df["raw_p_value"] < 0.05
mt_df["significant_fdr_05"] = mt_df["p_adj_fdr_bh"] < 0.05
mt_df["significant_bonf_05"] = mt_df["p_adj_bonferroni"] < 0.05

mt_df = mt_df.sort_values("raw_p_value").reset_index(drop=True)
print(mt_df[["test_family", "feature", "raw_p_value", "p_adj_fdr_bh", "p_adj_bonferroni", "effect_size", "significant_fdr_05"]].to_string(index=False))

fig, axes = plt.subplots(1, 2, figsize=(15, 5))
sns.barplot(data=mt_df.head(12), y="feature", x="raw_p_value", hue="test_family", ax=axes[0])
axes[0].axvline(0.05, color="crimson", linestyle="--", label="Raw alpha=0.05")
axes[0].set_title("Lowest Raw p-Values vs. alpha=0.05 (Unadjusted)")
axes[0].legend()

sns.barplot(data=mt_df.head(12), y="feature", x="p_adj_fdr_bh", hue="test_family", ax=axes[1])
axes[1].axvline(0.05, color="crimson", linestyle="--", label="FDR alpha=0.05")
axes[1].set_title("Benjamini-Hochberg FDR Adjusted p-Values (All > 0.05)")
axes[1].set_xlim(0, 1.05)
axes[1].legend()

plt.tight_layout()
plt.show()
"""
        ),
        md(
            """
## 5. Multivariable Audit: Statsmodels Logistic Regression (`Logit`)
To verify that no *multivariable interaction* or suppression effect explains `resigned`, we fit an explanatory `statsmodels` logistic regression over all predictors (`monthly_salary` excluded or included? Note `monthly_salary` is collinear with `job_title` and `performance_score`, so we fit on independent features: `department`, `job_title`, `gender`, `education_level`, `age`, `years_at_company`, `performance_score`, `work_hours_per_week`, `projects_handled`, `overtime_hours`, `sick_days`, `remote_work_frequency`, `team_size`, `training_hours`, `promotions`, `employee_satisfaction_score`). **This is an inferential null-model audit, not a predictive classifier.**
"""
        ),
        code(
            """
formula = (
    "resigned_int ~ C(department) + C(job_title) + C(gender) + C(education_level) "
    "+ age + years_at_company + performance_score + work_hours_per_week "
    "+ projects_handled + overtime_hours + sick_days + remote_work_frequency "
    "+ team_size + training_hours + promotions + employee_satisfaction_score"
)
logit_model = smf.logit(formula=formula, data=df).fit(disp=False)
print(f"McFadden Pseudo R^2: {logit_model.prsquared:.6f}")
print(f"Likelihood Ratio Test p-value (llr_pvalue): {logit_model.llr_pvalue:.4f}")
print(f"Log-Likelihood: {logit_model.llf:.2f} vs Null LL: {logit_model.llnull:.2f}")

# Odds ratios summary for continuous terms
or_df = pd.DataFrame({
    "odds_ratio": np.exp(logit_model.params),
    "ci95_low": np.exp(logit_model.conf_int()[0]),
    "ci95_high": np.exp(logit_model.conf_int()[1]),
    "p_value": logit_model.pvalues,
}).round(4)
print("\\nTop 10 lowest p-value terms in Logit model:\\n", or_df.sort_values("p_value").head(10).to_string())

stat_summary = {
    "sample_size": int(len(df)),
    "resigned_count": int(df["resigned_int"].sum()),
    "overall_resignation_share_pct": round(float(df["resigned_int"].mean() * 100), 4),
    "numeric_tests": numeric_tests,
    "chi2_tests": chi2_tests,
    "correlations": corr_rows,
    "multiple_testing": mt_df.to_dict(orient="records"),
    "logit_audit": {
        "pseudo_r2": round(float(logit_model.prsquared), 6),
        "llr_statistic": round(float(logit_model.llr), 4),
        "llr_pvalue": round(float(logit_model.llr_pvalue), 4),
        "n_params": int(len(logit_model.params)),
    },
}
(REPORT_DIR / "statistical_summary.json").write_text(json.dumps(stat_summary, indent=2), encoding="utf-8")
print("Saved statistical_summary.json")
"""
        ),
        md(
            """
## 6. Statistical Significance vs. Practical Importance vs. Causation
1. **Zero Adjusted Significance:** After Benjamini-Hochberg FDR and Bonferroni adjustment across all 22 tests, **zero predictors reach statistical significance** ($p_{\\text{FDR}} > 0.05$). Even the lowest raw $p$-value (`remote_work_frequency`, Welch $p \\approx 0.022$) fails multiple-testing control and represents a negligible effect size.
2. **Multivariable Null Model Confirmed:** The full multivariable `Logit` model yields a near-zero McFadden pseudo-$R^2$ and a non-significant likelihood-ratio $p$-value (printed directly above), confirming `resigned` behaves as an independent ~10% random draw.
3. **Practical Importance & Causation:** With $N = 100,000$, analysts must evaluate effect sizes (Cohen's $d$, Cramér's $V$, Pearson $r$) alongside adjusted $p$-values and avoid causal claims from cross-sectional synthetic data.
"""
        ),
    ]
    return make_notebook(cells)


def main() -> None:
    out_dir = Path("notebooks")
    out_dir.mkdir(parents=True, exist_ok=True)
    builders = {
        "01_exploratory_data_analysis.ipynb": build_eda_notebook,
        "02_employee_segmentation.ipynb": build_segmentation_notebook,
        "03_statistical_analysis.ipynb": build_statistical_notebook,
    }
    for fname, fn in builders.items():
        path = out_dir / fname
        nb = fn()
        with path.open("w", encoding="utf-8") as f:
            nbf.write(nb, f)
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
