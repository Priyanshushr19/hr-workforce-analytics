# Business Metric Definitions & Validation (Task 2)

Every metric below is defined mathematically for the cross-sectional employee snapshot (`N = 100,000`, inferred snapshot date `2024-09-04`). All empirical values are verified directly from `reports/profiling_summary.json`.

---

## 1. Overall Resignation Share (NOT Annual Attrition Rate)

- **Definition:** Proportion of all recorded employees in the snapshot whose `resigned` flag is `True`.
- **Formula:**
  $$\text{Overall Resignation Share (\%)} = \frac{\sum_{i=1}^{N} \mathbb{I}(\text{resigned}_i = \text{True})}{N} \times 100$$
- **Observed Value:** $\frac{10,010}{100,000} \times 100 = 10.01\%$ (`89,990` active / `10,010` resigned).
- **Why This Is NOT an Annual Attrition Rate:**
  - Standard annual attrition requires a defined time window $[t_0, t_1]$ (e.g., 12 months), exit timestamps (`resignation_date`), and average headcount $\frac{H_{t_0} + H_{t_1}}{2}$ over that exact period.
  - This dataset has **no `resignation_date`** and spans hires from `2014-09-07` to `2024-09-03`. Labeling `10.01%` as an annual attrition rate would misstate cumulative multi-year snapshot status as a 1-year turnover velocity.

## 2. Department-Level Resignation Share

- **Formula:** For department $d$,
  $$\text{Resignation Share}_d (\%) = \frac{\sum_{i \in d} \mathbb{I}(\text{resigned}_i = \text{True})}{N_d} \times 100$$
- **Observed Range:** `9.56%` (`IT`: `1,064 / 11,131`) to `10.54%` (`Finance`: `1,180 / 11,200`).
- **Statistical Validation:** $\chi^2 = 9.1795$, $\text{df} = 8$, $p = 0.3274$. Differences across departments are consistent with uniform random sampling around `10.01%`, not structural departmental attrition disparities.

## 3. Job-Role-Level Resignation Share

- **Formula:** For job title $j$,
  $$\text{Resignation Share}_j (\%) = \frac{\sum_{i \in j} \mathbb{I}(\text{resigned}_i = \text{True})}{N_j} \times 100$$
- **Observed Range:** `9.80%` (`Engineer`: `1,393 / 14,217`) to `10.26%` (`Manager`: `1,470 / 14,325`).
- **Statistical Validation:** $\chi^2 = 2.7163$, $\text{df} = 6$, $p = 0.8435$. No statistically significant role-level resignation differences exist.

## 4. Salary Comparisons

- **Definitions:** Mean, median, IQR, and total monthly payroll segmented by `job_title`, `department`, `performance_score`, and `resigned` status:
  $$\bar{S}_g = \frac{1}{N_g} \sum_{i \in g} \text{monthly\_salary}_i, \qquad \Delta \bar{S}_{\text{resigned}} = \bar{S}_{\text{resigned}} - \bar{S}_{\text{active}}$$
- **Observed Benchmarks:**
  - Overall: Mean `6,403.21`, Median `6,500`, Std `1,372.51` (min `3,850`, max `9,000`).
  - Resigned vs. Active: `6,396.94` vs. `6,403.91` ($\Delta = -6.97$, Welch $t = -0.4832$, $p = 0.6290$; medians both `6,500`).
  - By `job_title`: Means range from `4,545.15` (`Technician`) to `7,799.32` (`Engineer`) and `7,798.32` (`Manager`).
  - By `department`: Means cluster tightly from `6,377.86` (`Marketing`) to `6,417.25` (`Engineering`) with identical medians (`6,500`).
- **Limitation:** Because `monthly_salary` is 100% determined by `Base(job_title) * (1 + 0.1 * performance_score)` and all 7 roles are uniformly distributed across all 9 departments, department-level and demographic pay comparisons reflect synthetic uniform mixing rather than real pay-equity or market-benchmarking dynamics. Also, currency and gross/net basis are unspecified.

## 5. Tenure Comparisons

- **Definitions:** Mean/median `years_at_company` and resignation share per tenure bucket $k \in \{0,\dots,10\}$.
- **Observed Benchmarks:**
  - Resigned vs. Active: Mean `4.4828` vs. `4.4753` years ($\Delta = +0.0075$, Welch $t = 0.2478$, $p = 0.8043$; medians both `4.0`).
  - Across `years_at_company` `0`–`9`: Resignation share ranges from `9.62%` (year `2`) to `10.60%` (year `8`); year `10` shows `15.91%` (`7 / 44`) purely due to tiny sample size (`n = 44`, $\chi^2 = 12.9153$, $\text{df} = 10$, $p = 0.2284$).
- **Limitations:**
  1. `years_at_company` continues accruing up to `2024-09-04` even for resigned employees, so it is **not** tenure at exit.
  2. Bucket `10` (`n = 44`) is a single-day boundary artifact (`2014-09-07`) and must not be compared against full-year buckets (`n ≈ 10,000`) without sample-size caveats.
  3. `3,784` rows (`3.78%`) imply `age_at_hire < 18`.

## 6. Satisfaction Comparisons

- **Definitions:** Mean/median `employee_satisfaction_score` (scale `1.00`–`5.00`) across `resigned`, `department`, `job_title`, `performance_score`, and `remote_work_frequency`.
- **Observed Benchmarks:**
  - Overall: Mean `2.9991`, Median `3.00`, Std `1.1507`.
  - Resigned vs. Active: `2.9893` vs. `3.0002` ($\Delta = -0.0108$, Welch $t = -0.8958$, $p = 0.3704$).
- **Limitation:** Satisfaction shows near-zero correlation with all observed variables (`|r| <= 0.0061`) and cannot be interpreted as a driver of resignation or performance in this dataset.
