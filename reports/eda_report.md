# Exploratory Data Analysis (EDA) Report — Phase 3

**Notebook Executed:** [`notebooks/01_exploratory_data_analysis.ipynb`](../notebooks/01_exploratory_data_analysis.ipynb)  
**Dataset:** `data/processed/employee_workforce_cleaned.csv` (`100,000` records × `24` columns)  
**Machine-Readable Summary:** [`reports/eda_summary.json`](eda_summary.json)

---

## 1. Executive KPIs (Reconciled with Phase 2 SQL & Pandas)

| Metric | Value | Notes |
|---|---:|---|
| Total Employees | `100,000` | Zero missing values, zero duplicates |
| Active Employees (`resigned = False`) | `89,990` | `89.99%` of snapshot |
| Resigned Employees (`resigned = True`) | `10,010` | `10.01%` cross-sectional resignation share (**NOT** annual attrition rate) |
| Mean Monthly Salary | `6,403.21` | Currency unit unspecified; 100% deterministic by role & performance |
| Median Monthly Salary | `6,500.00` | Range `3,850`–`9,000` (28 distinct values) |
| Mean Employee Satisfaction | `2.9991` | `1.00`–`5.00` uniform distribution |
| Mean Age | `41.03` | Range `22`–`60` |
| Mean Years at Company | `4.48` | Accrues to `2024-09-04` even for resigned staff |

---

## 2. Key Visual & Empirical Findings

1. **Balanced Demographics:** Gender is split `48.03%` Male (`48,031`), `48.00%` Female (`48,001`), and `3.97%` Other (`3,968`). Education distribution is `50.04%` Bachelor, `30.00%` High School, `14.90%` Master, and `5.05%` PhD.
2. **Uniform Org & Role Structure:** The 9 departments each hold `10,956`–`11,216` employees (`~11.1%` each), and the 7 job titles each hold `14,195`–`14,507` employees (`~14.3%` each). Cross-tabulation shows `1,508`–`1,682` employees in every `Department × Job Title` cell.
3. **Deterministic Compensation Bands:** `monthly_salary` equals `Base(job_title) * (1 + 0.1 * performance_score)` across all `100,000` rows (`r = 0.5100` with `performance_score`). `Engineer` and `Manager` have identical ranges (`6,600`–`9,000`), while `Technician` spans `3,850`–`5,250`. Across `Q1`–`Q4` salary quartiles, resignation share stays flat (`9.92%`–`10.17%`).
4. **Tenure & Hiring Cohorts:** Tenure buckets `0`–`9` contain `9,732`–`10,272` employees each, whereas `years_at_company = 10` contains only `44` employees (single-day boundary `2014-09-07`), explaining its noisy `15.91%` (`7/44`) resignation share. Full hire years `2015`–`2023` average `~10,000` hires/year (`2014` and `2024` are partial years), with cumulative resignation share spanning `9.67%`–`10.72%`.
5. **Operational & Satisfaction Metrics:** `work_hours_per_week` (`mean 44.96`), `overtime_hours` (`mean 14.51`), `training_hours` (`mean 49.51`), `sick_days` (`mean 7.01`), `performance_score` (`mean 3.00`), and `employee_satisfaction_score` (`mean 3.00`) are uniformly distributed and mutually uncorrelated (`|r| < 0.01`).
6. **Active vs. Resigned Overlap:** Density curves for salary, satisfaction, age, and tenure overlap virtually identically between active and resigned employees.

---

## 3. Data Limitations Confirmed During EDA

- **No `resignation_date`:** Prevents calculating annual attrition rates, monthly churn trends, or survival curves.
- **Snapshot Tenure Accrual:** `years_at_company` measures elapsed time from `hire_date` to `2024-09-04` for resigned employees too.
- **Cross-Field Synthetic Artifacts Preserved via Flags:** `3,784` rows (`3.78%`) have `implied_age_at_hire < 18`; `6,764` rows (`6.76%`) have `promotions > 0` at `years_at_company == 0`; `34,605` rows (`34.61%`) combine `work_hours_per_week <= 40` with `overtime_hours > 0`.
