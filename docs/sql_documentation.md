# SQL Concepts & Query Governance Documentation (Phase 2)

**Query Suite:** [`sql/02_business_queries.sql`](../sql/02_business_queries.sql)  
**Target Engine:** MySQL 8.0+

---

## 1. Key Analytical & SQL Principles Applied

### 1.1 Correct Denominators & Guarding Against Division by Zero
- Every rate or share query uses `NULLIF(COUNT(*), 0)` in the denominator so an empty segment returns `NULL` instead of throwing a division-by-zero error.
- **Cross-Sectional Resignation Share vs. Annual Attrition Rate:** Because `resigned` is a static boolean without `resignation_date`, all resignation percentages use:
  $$\frac{\text{SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END)}}{\text{NULLIF(COUNT(*), 0)}} \times 100$$
  and are explicitly named `resignation_share_pct` (never `annual_attrition_rate`).

### 1.2 NULL Handling
- Although Phase 1 verified `0` NULLs in the cleaned dataset, queries defensively use `COALESCE(...)`, `NULLIF(...)`, and explicit `WHERE col IS NOT NULL` inside median and quantile window calculations so the SQL remains production-safe if future data loads introduce NULLs.

### 1.3 Median Calculation in MySQL 8
MySQL 8 does not provide a native `MEDIAN()` aggregate function. Queries compute exact medians using `ROW_NUMBER()` and `COUNT(*) OVER (...)`:
```sql
WITH ranked AS (
    SELECT
        group_col,
        metric_col,
        ROW_NUMBER() OVER (PARTITION BY group_col ORDER BY metric_col) AS rn,
        COUNT(*) OVER (PARTITION BY group_col) AS cnt
    FROM employees
    WHERE metric_col IS NOT NULL
)
SELECT
    group_col,
    ROUND(AVG(metric_col), 2) AS median_val
FROM ranked
WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
GROUP BY group_col;
```
For odd `cnt`, `FLOOR` and `CEIL` select the single middle row; for even `cnt`, `AVG` averages the two middle rows.

### 1.4 Window Functions, Ranking, Quartiles, and Lag/Lead
- **`SUM(...) OVER ()` / `SUM(...) OVER (PARTITION BY ...)`:** Computes workforce share (`pct_of_total`) and cumulative headcount without extra self-joins.
- **`NTILE(4)`:** Segments employee salaries into exact 4 quartiles (`Q1`–`Q4`) and compares resignation share and satisfaction across compensation tiers.
- **`RANK()` vs. `DENSE_RANK()` vs. `ROW_NUMBER()`:**
  - `RANK()` leaves gaps after ties (useful for department/role leaderboard comparisons).
  - `DENSE_RANK()` assigns consecutive ranks on ties (used for pay-tier and performance-tier rankings).
  - `ROW_NUMBER()` enforces strict deterministic ordering for top-N per group and exact median extraction.
- **`LAG()` / `LEAD()`:** Used across ordered `hire_year` cohorts (`2014`–`2024`) and `performance_score` tiers (`1`–`5`) to inspect sequential changes in headcount, salary, and resignation share, while documenting that hire-year deltas do not represent longitudinal attrition velocity.

### 1.5 Avoiding Misleading Percentages
- Small-sample buckets—specifically `years_at_company = 10` (`n = 44` vs. `~10,000` in buckets `0`–`9`)—are surfaced alongside raw `headcount` and `resigned_count` columns and grouped into meaningful tenure bands (`0–1`, `2–4`, `5–7`, `8–10`) to prevent misinterpreting noisy single-day artifacts.
- Queries checking synthetic anomalies (`flag_implausible_hire_age`, `flag_promo_at_zero_tenure`) compare full-dataset KPIs vs. plausible-cohort KPIs side by side.

---

## 2. MySQL 8 Reference vs. Local DuckDB Runtime Adaptations

To enable reproducible local SQL execution without requiring a MySQL Server or Docker daemon, the project keeps **both**:
- **MySQL 8 Reference Layer (Not yet executed):** [`sql/01_schema.sql`](../sql/01_schema.sql), [`sql/02_business_queries.sql`](../sql/02_business_queries.sql), [`src/load_mysql.py`](../src/load_mysql.py), and [`src/run_sql_queries.py`](../src/run_sql_queries.py).
- **DuckDB Local Runtime Layer (Executed & Reconciled):** [`sql/duckdb/01_schema.sql`](../sql/duckdb/01_schema.sql), [`sql/duckdb/02_business_queries.sql`](../sql/duckdb/02_business_queries.sql), [`src/load_duckdb.py`](../src/load_duckdb.py), and [`src/run_duckdb_queries.py`](../src/run_duckdb_queries.py).

### 2.1 Explicit Syntax Differences Handled

| Feature | MySQL 8 Reference Syntax | DuckDB Local Adaptation | Affected Files / Queries |
|---|---|---|---|
| Database & Engine DDL | `CREATE DATABASE`, `USE`, `ENGINE=InnoDB`, `CHARSET`, `COLLATE` | Omitted (single-file DuckDB database) | `sql/duckdb/01_schema.sql` |
| Integer & PK Types | `TINYINT/SMALLINT/INT UNSIGNED`, `AUTO_INCREMENT` | `INTEGER` with explicit deterministic surrogate IDs | `sql/duckdb/01_schema.sql` |
| Secondary Indexes | Inline `INDEX idx_... (...)` inside `CREATE TABLE` | Separate `CREATE INDEX IF NOT EXISTS ...` statements | `sql/duckdb/01_schema.sql` |
| Boolean Predicates | `resigned = 1` / `resigned = 0`, `flag = 0` (`TINYINT(1)`) | `resigned = TRUE` / `resigned = FALSE`, `flag = FALSE` (`BOOLEAN`) | Views + `q01`, `q02`, `q06`–`q11`, `q14`–`q15`, `q18`–`q26`, `q28`, `q30`–`q32` |
| Median Midpoint Division | `FLOOR((cnt + 1) / 2)`, `CEIL((cnt + 1) / 2)` | `CAST(FLOOR((cnt + 1) / 2.0) AS BIGINT)` / `CEIL((cnt + 1) / 2.0)` | `q12`, `q13`, `q14`, `q16`, `q27` |
| String Concatenation / Cast | `CONCAT('Q', salary_quartile)` | `CONCAT('Q', CAST(salary_quartile AS VARCHAR))` | `q15` |
| Salary Formula Rounding | `ROUND(j.base_monthly_salary * (1 + 0.1 * e.performance_score))` | `CAST(ROUND(j.base_monthly_salary * (1.0 + 0.1 * e.performance_score), 0) AS INTEGER)` | `q17` |
| Window Division Precision | `SUM(SUM(...)) OVER () / NULLIF(...)` | Multiplied numerator by `1.0` to guarantee floating-point division | `q16` |

### 2.2 Adaptation Inventory Across All 32 Queries

- **0 queries dropped or altered in analytical logic:** All 32 queries (`q01` through `q32`) execute against DuckDB and preserve exact denominators, groupings, window partitions, and business metric definitions.
- **Unchanged query logic (`q03`, `q04`, `q05`, `q29` — 4 queries):** Run identically in DuckDB and MySQL 8 with zero query edits.
- **Boolean literal adaptation only (`q01`, `q02`, `q06`–`q11`, `q18`–`q26`, `q28`, `q30`–`q32` — 21 queries):** Replaced MySQL `1`/`0` boolean comparisons with `TRUE`/`FALSE`.
- **Median / precision / cast adaptation (`q12`, `q13`, `q14`, `q15`, `q16`, `q17`, `q27` — 7 queries; `q14` & `q15` also include boolean `TRUE`/`FALSE`):** Added floating-point divisors (`2.0`, `1.0`), explicit `CAST(... AS BIGINT/VARCHAR/INTEGER)`, and `ROUND(x, 0)` for strict DuckDB typing.

### 2.3 Migrating to MySQL 8 Later

When a MySQL 8 server is available, set `.env` from `.env.example` and run:
```bash
python -m src.load_mysql
python -m src.run_sql_queries
python -m src.reconcile_sql --engine "MySQL 8"
```
No query logic or reconciliation thresholds need to change.

