# Phase 1 Validation Report

## 1. Record & Integrity Summary

| Metric | Value |
|---|---|
| Raw Record Count | 100,000 |
| Raw Column Count | 20 |
| Clean Record Count | 100,000 |
| Clean Column Count | 24 |
| Raw Exact Row Duplicates | 0 |
| Raw Duplicate `Employee_ID` | 0 |
| Clean Exact Row Duplicates | 0 |
| Clean Duplicate `employee_id` | 0 |
| Raw Missing Values (Total) | 0 |
| Clean Missing Values (Total) | 0 |

### Integrity Assertions

- `row_count_preserved`: **True**
- `resigned_count_exact_match`: **True**
- `monthly_salary_sum_exact_match`: **True**
- `zero_clean_missing_values`: **True**
- `zero_clean_id_duplicates`: **True**
- `raw_sha256_intact`: **True**

## 2. Missing-Value Summary

All 20 raw columns and all 24 processed columns contain **0** missing values (`0.0000%`), 0 whitespace-only strings, and 0 placeholder tokens (`NULL`, `N/A`, `None`, `Unknown`, `-`, `?`).

## 3. Transformation Summary

| Step | Action | Rows Affected | Details |
|---:|---|---:|---|
| 1 | `standardize_column_names` | 100,000 | Renamed 20 source columns from Pascal_Snake_Case to snake_case. |
| 2 | `missing_and_placeholder_audit` | 0 | Normalized whitespace on string columns and checked for placeholder tokens (['', '-', '?', 'n/a', 'na', 'nan', 'none', 'null', 'unknown']); converted=0, remaining_nulls=0. |
| 3 | `standardize_and_validate_categoricals` | 0 | Validated department, gender, job_title, and education_level against canonical sets; 0 unexpected values. |
| 4 | `duplicate_verification` | 0 | Checked exact row duplicates (0) and duplicate employee_id (0); 0 rows removed. |
| 5 | `enforce_data_types_and_date_precision` | 100,000 | Stripped constant synthetic time suffix (08:03:05.556036) from hire_date -> YYYY-MM-DD; cast monthly_salary from float64 to lossless int64; enforced integer, float64(2dp), and bool types. |
| 6 | `add_non_destructive_audit_and_cohort_columns` | 100,000 | Retained all 100,000 rows (0 IQR outliers removed). Added hire_year, implied_age_at_hire, flag_implausible_hire_age (3784 True), and flag_promo_at_zero_tenure (6764 True) for transparent filtering. |

## 4. Final Column List (Processed Dataset)

| # | Column Name | Pandas/CSV Type | Origin |
|---:|---|---|---|
| 1 | `employee_id` | `int64` | Standardized Source |
| 2 | `department` | `str` | Standardized Source |
| 3 | `gender` | `str` | Standardized Source |
| 4 | `age` | `int64` | Standardized Source |
| 5 | `job_title` | `str` | Standardized Source |
| 6 | `hire_date` | `str` | Standardized Source |
| 7 | `years_at_company` | `int64` | Standardized Source |
| 8 | `education_level` | `str` | Standardized Source |
| 9 | `performance_score` | `int64` | Standardized Source |
| 10 | `monthly_salary` | `int64` | Standardized Source |
| 11 | `work_hours_per_week` | `int64` | Standardized Source |
| 12 | `projects_handled` | `int64` | Standardized Source |
| 13 | `overtime_hours` | `int64` | Standardized Source |
| 14 | `sick_days` | `int64` | Standardized Source |
| 15 | `remote_work_frequency` | `int64` | Standardized Source |
| 16 | `team_size` | `int64` | Standardized Source |
| 17 | `training_hours` | `int64` | Standardized Source |
| 18 | `promotions` | `int64` | Standardized Source |
| 19 | `employee_satisfaction_score` | `float64` | Standardized Source |
| 20 | `resigned` | `bool` | Standardized Source |
| 21 | `hire_year` | `int64` | Derived / Audit Flag |
| 22 | `implied_age_at_hire` | `int64` | Derived / Audit Flag |
| 23 | `flag_implausible_hire_age` | `bool` | Derived / Audit Flag |
| 24 | `flag_promo_at_zero_tenure` | `bool` | Derived / Audit Flag |

## 5. Dataset Limitations

1. **No Resignation Date or Snapshot Date Column:** `resigned` is a static boolean flag. Cross-sectional resignation share (`10.01%`) cannot be reported as an annual attrition rate or used for survival/time-to-quit modeling.
2. **Synthetic Snapshot Tenure Formula:** `years_at_company` equals `floor((2024-09-04 - hire_date).days / 365)` for all 100,000 rows—including resigned employees—meaning tenure for resigned staff measures elapsed time since hire rather than actual tenure at exit.
3. **Deterministic Compensation Structure:** `monthly_salary` is 100% determined by `Base(job_title) * (1 + 0.1 * performance_score)` with zero variance across `department`, `gender`, `education_level`, or `years_at_company`.
4. **Synthetic Statistical Independence:** `resigned` shows no statistically significant relationship with any feature after multiple-testing correction, limiting predictive attrition modeling.
5. **Cross-Field Synthetic Artifacts:** 3,784 rows (`3.78%`) have `implied_age_at_hire < 18` (down to age 12), 6,764 rows (`6.76%`) have `promotions > 0` with `years_at_company == 0`, and 34,605 rows (`34.61%`) have `work_hours_per_week <= 40` alongside `overtime_hours > 0`.
6. **Uniform Cross-Department Role Mix:** All 7 job titles appear uniformly (~1,508–1,682 rows each) across all 9 departments (e.g., `Engineer` in `HR`, `Developer` in `Legal`).
