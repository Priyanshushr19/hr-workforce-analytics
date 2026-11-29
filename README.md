# HR Workforce Analytics & Employee Retention Intelligence Platform

**Phase 1: Dataset Audit and Project Foundation (Completed)**

An industry-oriented Data Analyst portfolio project built with rigorous data governance, statistical metric validation, and reproducible Python engineering. Instead of assuming clean data or inventing unsupported attrition narratives, Phase 1 empirically audits the source dataset, exposes synthetic data generation artifacts, establishes mathematically sound KPI definitions, and builds a tested cleaning and validation pipeline.

---

## Key Phase 1 Findings

Auditing `data/raw/Extended_Employee_Performance_and_Productivity_Data.csv` (`100,000` rows × `20` columns) revealed:

- **High Structural Hygiene:** `0` missing values, `0` placeholder strings, `0` exact row duplicates, `0` duplicate `Employee_ID`s (`1`–`100,000`), and `0` statistical IQR outliers.
- **No Resignation Date / Snapshot Date:** `Resigned` is a static boolean flag (`10,010` True / `10.01%`). Because no exit dates exist, `10.01%` is a **cross-sectional resignation share**, not an annual attrition rate.
- **Deterministic Compensation & Tenure Formulas:**
  - `Monthly_Salary = Base(Job_Title) * (1 + 0.1 * Performance_Score)` holds for **100,000 / 100,000** rows (`Technician` base `3,500` up to `Engineer`/`Manager` base `6,000`).
  - `Years_At_Company = floor((2024-09-04 - Hire_Date).days / 365)` holds for **100,000 / 100,000** rows—including resigned employees—meaning `Years_At_Company` does not measure true tenure at exit.
- **Synthetic Independence & Cross-Field Anomalies:**
  - `Resigned` shows no statistically significant relationship with department ($\chi^2 p=0.3274$), role ($p=0.8435$), salary ($p=0.6290$), or satisfaction ($p=0.3704$).
  - `3,784` rows (`3.78%`) have `Age - Years_At_Company < 18` (down to age `12`), and `6,764` rows (`6.76%`) have `Promotions > 0` with `Years_At_Company == 0`. Both are preserved and surfaced via transparent audit flags (`flag_implausible_hire_age`, `flag_promo_at_zero_tenure`).

---

## Project Documentation

- [Architecture](docs/architecture.md)
- [Data Dictionary](docs/data_dictionary.md)
- [Data Quality Report](docs/data_quality_report.md)
- [Metric Definitions & Limitations](docs/metric_definitions.md)
- [Validation Report](docs/validation_report.md)

---

## Reproducing Phase 1 & Phase 2 (Local DuckDB Runtime)

```bash
pip install -r requirements.txt

# Phase 1: Profile, Clean, Validate
python -m src.profiling
python -m src.clean_data
python -m src.validate_data

# Phase 2 (Local DuckDB): Load 100K rows, Run 32 Queries, Reconcile vs. Pandas
python -m src.load_duckdb
python -m src.run_duckdb_queries
python -m src.reconcile_sql --engine "DuckDB 2.0.1"

# Automated Test Suite
python -m pytest -v
```

> **MySQL 8 Readiness:** Reference MySQL 8 scripts (`sql/01_schema.sql`, `sql/02_business_queries.sql`, `src/load_mysql.py`, `src/run_sql_queries.py`) are preserved and ready for future MySQL 8 execution once a server and `.env` credentials are configured (`MySQL 8` has not been executed locally).

---

## Roadmap

- **Phase 1 (Done):** Dataset profiling, metric validation, cleaning pipeline, verification, documentation foundation.
- **Phase 2 (Done via Local DuckDB; MySQL 8 Reference Ready):** Relational schema, 32 analytical queries, CSV exports (`data/exports/sql/`), and SQL-vs-Pandas KPI reconciliation.
- **Phase 3 (Done):** EDA, deterministic employee segmentation, inferential statistics (`SciPy`/`Statsmodels`), `excel/HR_Workforce_Analytics.xlsx`, and Phase 3 analytical reports.
- **Phase 4 (Next):** Executive BI dashboard (not started yet).
