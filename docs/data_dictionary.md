# Data Dictionary

**Source Dataset:** `data/raw/Extended_Employee_Performance_and_Productivity_Data.csv` (100,000 rows, 20 columns; read-only)  
**Processed Dataset:** `data/processed/employee_workforce_cleaned.csv` (100,000 rows, 24 columns)

## 1. Standardized Source Columns (20 Columns)

| # | Clean Column | Raw Column | Raw Type | Clean Type | Observed Values / Range | Business Meaning & Analytical Notes |
|---:|---|---|---|---|---|---|
| 1 | `employee_id` | `Employee_ID` | `int64` | `int64` | `1` to `100,000` (contiguous, 100% unique) | Primary employee identifier. Key only; excluded from statistical modeling/aggregations. |
| 2 | `department` | `Department` | `str` | `str` | 9 departments: `Customer Support` (11,116), `Engineering` (10,956), `Finance` (11,200), `HR` (10,960), `IT` (11,131), `Legal` (11,118), `Marketing` (11,216), `Operations` (11,181), `Sales` (11,122) | Organizational unit. Uniformly distributed (~11.0–11.2% each) across all 7 job titles. |
| 3 | `gender` | `Gender` | `str` | `str` | `Male` (48,031 / 48.03%), `Female` (48,001 / 48.00%), `Other` (3,968 / 3.97%) | Self-reported gender category. |
| 4 | `age` | `Age` | `int64` | `int64` | `22` to `60` (mean `41.03`, median `41.0`, std `11.24`) | Employee age in years at snapshot. Sampled independently of `years_at_company` (`r = 0.0001`). |
| 5 | `job_title` | `Job_Title` | `str` | `str` | 7 titles: `Specialist` (14,507), `Manager` (14,325), `Technician` (14,285), `Analyst` (14,261), `Engineer` (14,217), `Consultant` (14,210), `Developer` (14,195) | Role classification. Directly determines base pay band for `monthly_salary`. |
| 6 | `hire_date` | `Hire_Date` | `str` (timestamp) | `str` (`YYYY-MM-DD`) | `2014-09-07` to `2024-09-03` (all 3,650 calendar days covered) | Employee hire date. Constant artificial time suffix `08:03:05.556036` stripped during cleaning. |
| 7 | `years_at_company` | `Years_At_Company` | `int64` | `int64` | `0` to `10` (mean `4.48`, median `4.0`, std `2.87`; `10` has only 44 rows) | Elapsed integer years between `hire_date` and inferred snapshot `2024-09-04` (`floor(days / 365)`). **Caveat:** Computed identically for resigned employees, so it does not measure true tenure at exit. |
| 8 | `education_level` | `Education_Level` | `str` | `str` | `Bachelor` (50,041 / 50.04%), `High School` (30,004 / 30.00%), `Master` (14,904 / 14.90%), `PhD` (5,051 / 5.05%) | Highest attained education level. Zero measurable impact on salary (`mean` \$6,398–\$6,432) or resignation share. |
| 9 | `performance_score` | `Performance_Score` | `int64` | `int64` | Discrete integers `1` to `5` (~20.0% per tier; mean `3.00`, std `1.41`) | Ordinal performance rating (`1` lowest to `5` highest). Drives a deterministic +10% base-salary step per point (`r = 0.5100` with `monthly_salary`). |
| 10 | `monthly_salary` | `Monthly_Salary` | `float64` | `int64` | `3,850` to `9,000` (28 distinct values; mean `6,403.21`, median `6,500`, std `1,372.51`; currency unit unspecified) | Gross monthly salary proxy. 100% deterministic: `Base(job_title) * (1 + 0.1 * performance_score)`. Cast losslessly from `float64` to `int64`. |
| 11 | `work_hours_per_week` | `Work_Hours_Per_Week` | `int64` | `int64` | `30` to `60` (mean `44.96`, median `45.0`, std `8.94`) | Reported weekly work hours. Independent of `overtime_hours` (`r = 0.0058`). |
| 12 | `projects_handled` | `Projects_Handled` | `int64` | `int64` | `0` to `49` (mean `24.43`, median `24.0`, std `14.47`; 1,973 zeros) | Count of projects handled (reporting window unspecified in source metadata). |
| 13 | `overtime_hours` | `Overtime_Hours` | `int64` | `int64` | `0` to `29` (mean `14.51`, median `15.0`, std `8.66`; 3,326 zeros) | Reported overtime hours (period unspecified; 34,605 rows have `work_hours_per_week <= 40` and `overtime_hours > 0`). |
| 14 | `sick_days` | `Sick_Days` | `int64` | `int64` | `0` to `14` (mean `7.01`, median `7.0`, std `4.33`; 6,715 zeros) | Reported sick days taken (period unspecified). |
| 15 | `remote_work_frequency` | `Remote_Work_Frequency` | `int64` | `int64` | Discrete values `{0, 25, 50, 75, 100}` (~20% each; mean `50.09`, std `35.35`) | Percentage of work performed remotely (`0%` onsite to `100%` fully remote). |
| 16 | `team_size` | `Team_Size` | `int64` | `int64` | `1` to `19` (mean `10.01`, median `10.0`, std `5.50`) | Reported size of employee's team. |
| 17 | `training_hours` | `Training_Hours` | `int64` | `int64` | `0` to `99` (mean `49.51`, median `49.0`, std `28.89`; 1,015 zeros) | Reported training hours completed (period unspecified). |
| 18 | `promotions` | `Promotions` | `int64` | `int64` | Discrete values `{0, 1, 2}` (~33.3% each; mean `1.00`, std `0.82`) | Count of promotions received. **Caveat:** 6,764 rows have `years_at_company == 0` with `1` or `2` promotions. |
| 19 | `employee_satisfaction_score` | `Employee_Satisfaction_Score` | `float64` | `float64` | `1.00` to `5.00` (401 discrete 0.01-step values; mean `3.00`, median `3.00`, std `1.15`) | Satisfaction rating on a 1.00–5.00 scale. Independent of salary (`r = 0.0011`), performance (`r = 0.0017`), and resignation (`p = 0.3704`). |
| 20 | `resigned` | `Resigned` | `bool` | `bool` | `False` (89,990 / 89.99%), `True` (10,010 / 10.01%) | Point-in-time resignation flag. **No resignation date or exit reason exists.** |

## 2. Derived & Data-Quality Audit Columns (4 Columns)

Added non-destructively in `data/processed/employee_workforce_cleaned.csv` so downstream SQL/BI queries can inspect or filter synthetic anomalies without altering or deleting source rows:

| # | Column Name | Type | Derivation | Purpose |
|---:|---|---|---|---|
| 21 | `hire_year` | `int64` | Year extracted from `hire_date` (`2014`–`2024`) | Enables hire-cohort grouping without re-parsing date strings. |
| 22 | `implied_age_at_hire` | `int64` | `age - years_at_company` (`12` to `60`) | Exposes chronological plausibility of age vs. tenure. |
| 23 | `flag_implausible_hire_age` | `bool` | `implied_age_at_hire < 18` (`3,784` True / `3.78%`) | Flags records where `Age` and `Hire_Date` imply hiring as a minor. |
| 24 | `flag_promo_at_zero_tenure` | `bool` | `(years_at_company == 0) & (promotions > 0)` (`6,764` True / `6.76%`) | Flags records reporting 1–2 promotions with `< 1` year at company. |
