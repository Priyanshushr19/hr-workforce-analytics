# Data Quality & Profiling Report (Phase 1)

**Dataset Audited:** `data/raw/Extended_Employee_Performance_and_Productivity_Data.csv`  
**SHA-256 (Raw):** `2b1e07caf58e7678a780d428c1a8893a95d9c4a556134fd8e7368db5ed596cdb`  
**Audit Scripts:** `src/profiling.py`, `src/validate_data.py`

---

## 1. Structural Verification
- **Row Count:** `100,000` records.
- **Column Count:** `20` columns.
- **Primary Key (`Employee_ID`):** Contiguous integers `1` through `100,000` (`is_monotonic_increasing = True`, `0` nulls, `0` duplicates).
- **Exact Row Duplicates:** `0`.

## 2. Missing Values & String Hygiene
- **Null / NaN Values:** `0` across all 20 columns (`0.0000%` missingness).
- **Whitespace & Placeholders:** `0` leading/trailing whitespace discrepancies, `0` empty strings, `0` placeholder tokens (`NULL`, `N/A`, `None`, `Unknown`, `-`, `?`), and `0` non-ASCII characters across all string columns (`Department`, `Gender`, `Job_Title`, `Hire_Date`, `Education_Level`).

## 3. Categorical Consistency
All four categorical columns use clean, canonical labels with zero casing variants or typos:
- `Department` (9 values): `Marketing` (11,216), `Finance` (11,200), `Operations` (11,181), `IT` (11,131), `Sales` (11,122), `Legal` (11,118), `Customer Support` (11,116), `HR` (10,960), `Engineering` (10,956).
- `Gender` (3 values): `Male` (48,031), `Female` (48,001), `Other` (3,968).
- `Job_Title` (7 values): `Specialist` (14,507), `Manager` (14,325), `Technician` (14,285), `Analyst` (14,261), `Engineer` (14,217), `Consultant` (14,210), `Developer` (14,195).
- `Education_Level` (4 values): `Bachelor` (50,041), `High School` (30,004), `Master` (14,904), `PhD` (5,051).

## 4. Numerical Distributions & Outlier Audit
No negative values or statistical IQR (`1.5 * IQR`) outliers were detected in any numerical column (`out_low = 0`, `out_high = 0` across all 14 numeric columns):

| Column | Mean | Std | Min | Median | Max | Zeros | IQR Outliers |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Age` | 41.03 | 11.24 | 22 | 41.0 | 60 | 0 | 0 |
| `Years_At_Company` | 4.48 | 2.87 | 0 | 4.0 | 10 | 10,083 | 0 |
| `Performance_Score` | 3.00 | 1.41 | 1 | 3.0 | 5 | 0 | 0 |
| `Monthly_Salary` | 6,403.21 | 1,372.51 | 3,850 | 6,500.0 | 9,000 | 0 | 0 |
| `Work_Hours_Per_Week` | 44.96 | 8.94 | 30 | 45.0 | 60 | 0 | 0 |
| `Projects_Handled` | 24.43 | 14.47 | 0 | 24.0 | 49 | 1,973 | 0 |
| `Overtime_Hours` | 14.51 | 8.66 | 0 | 15.0 | 29 | 3,326 | 0 |
| `Sick_Days` | 7.01 | 4.33 | 0 | 7.0 | 14 | 6,715 | 0 |
| `Remote_Work_Frequency` | 50.09 | 35.35 | 0 | 50.0 | 100 | 19,837 | 0 |
| `Team_Size` | 10.01 | 5.50 | 1 | 10.0 | 19 | 0 | 0 |
| `Training_Hours` | 49.51 | 28.89 | 0 | 49.0 | 99 | 1,015 | 0 |
| `Promotions` | 1.00 | 0.82 | 0 | 1.0 | 2 | 33,296 | 0 |
| `Employee_Satisfaction_Score` | 3.00 | 1.15 | 1.00 | 3.00 | 5.00 | 0 | 0 |

## 5. Synthetic Generation Artifacts & Cross-Field Plausibility Findings
Deep cross-field profiling uncovered six structural artifacts inherent to the synthetic data generator:

1. **Constant Artificial Timestamp on `Hire_Date`:** Every single row (`100,000 / 100,000`) ends with the identical clock suffix `08:03:05.556036` (spanning all `3,650` calendar days from `2014-09-07` through `2024-09-03`).
2. **Exact Deterministic Tenure (`Years_At_Company`):** For `100,000 / 100,000` rows, `Years_At_Company == floor((2024-09-04 08:03:05.556036 - Hire_Date).days / 365)`.
   - **Critical impact:** This formula applies equally to `Resigned == True` and `Resigned == False`, proving `Years_At_Company` measures elapsed time from hire to the synthetic generation date (`2024-09-04`), **not** tenure at resignation.
   - Because `max_days = 3650`, `Years_At_Company == 10` contains only `44` rows (all hired on `2014-09-07`), creating an artificial cliff compared to ~9,732–10,272 rows per year for `0`–`9`.
3. **100% Deterministic Salary Schedule (`Monthly_Salary`):** Every single row (`100,000 / 100,000`) satisfies `Monthly_Salary = Base(Job_Title) * (1 + 0.1 * Performance_Score)` where `Technician=3500`, `Analyst=4000`, `Specialist=4500`, `Developer=5000`, `Consultant=5500`, `Engineer=6000`, `Manager=6000`. Note that `Engineer` and `Manager` share identical pay bands (`6,600`–`9,000`), and compensation has zero variation by `Department`, `Gender`, `Education_Level`, or `Years_At_Company`.
4. **Implausible Implied Age at Hire:** `3,784` rows (`3.78%`) have `Age - Years_At_Company < 18` (minimum `12` years old; `1,503` rows `< 16`). Additionally, `838` rows have `Education_Level == "PhD"` with `Age - Years_At_Company < 24`.
5. **Promotions at Zero Tenure & Overtime vs. Weekly Hours:** `6,764` rows (`6.76%` of dataset; `67.08%` of `Years_At_Company == 0`) report `1` or `2` promotions despite `Years_At_Company == 0`. Separately, `34,605` rows (`34.61%`) report `Work_Hours_Per_Week <= 40` alongside `Overtime_Hours > 0` (since reporting period—weekly vs. monthly/annual—is undocumented and the two fields have `r = 0.0058`).
6. **Statistical Independence of `Resigned`:** Overall resignation share is `10.01%` (`10,010 / 100,000`). Chi-square tests across all categorical/discrete columns (`p = 0.0735` to `0.9690`) and Welch t-tests across 12 of 13 numeric columns (`p = 0.2638` to `0.9636`) show no separation between active and resigned employees. Only `Remote_Work_Frequency` shows `p = 0.0220` (`diff = +0.85` on a 0–100 scale, `r = 0.0072`), which is non-significant after multiple-testing adjustment (Bonferroni threshold `0.0024`).

## 6. Column Suitability & Cohort Analysis Assessment

- **Constant Columns:** None (`0` constant columns; however, the time-of-day component `08:03:05.556036` of `Hire_Date` is constant across all rows and was stripped).
- **Redundant / Collinear Columns:** `Years_At_Company` is deterministically derived from `Hire_Date` (relative to `2024-09-04`); `Monthly_Salary` is deterministically derived from `(Job_Title, Performance_Score)`. Both are retained because they represent core HR business concepts, but analysts must avoid treating them as independent signals in regression models.
- **Identifier Key:** `Employee_ID` is a sequential key (`1..100,000`) suitable only for joins/deduplication, not aggregation or modeling.
- **Cohort Analysis Assessment:** `Hire_Date` supports **hire-year cohort composition** and **cumulative point-in-time resignation share by hire cohort** (`9.67%` to `10.72%` across `2014`–`2024`). It does **not** support true retention curves, survival analysis, or period-over-period annual attrition rates because `Resignation_Date` is absent and `Years_At_Company` does not stop accruing at exit.
