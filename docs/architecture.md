# Platform Architecture — HR Workforce Analytics & Employee Retention Intelligence

## 1. Phase Overview & Current Status

| Phase | Scope | Status |
|---|---|---|
| **Phase 1** | Dataset audit, business metric validation, reproducible Python cleaning pipeline, documentation foundation, and verification | **Completed** |
| **Phase 2** | Relational database schema, 32 analytical SQL queries, CSV exports, and Pandas KPI reconciliation | **Completed (Local DuckDB 2.0.1; MySQL 8 reference ready, not yet executed)** |
| **Phase 3** | EDA, employee segmentation, inferential statistics (SciPy/Statsmodels), Excel workbook, and analytical reports | **Completed** |
| **Phase 4** | Interactive BI dashboard (Power BI / Tableau / Streamlit) with metric guardrails | Planned (Not started) |

---

## 2. Repository Structure

```text
Data2/
├── data/
│   ├── raw/                     # Immutable source CSV (SHA-256 verified)
│   └── processed/               # Standardized, typed, audit-flagged CSV
├── docs/
│   ├── architecture.md          # System design & layered data flow
│   ├── data_dictionary.md       # Source + derived schema specification
│   ├── data_quality_report.md   # Empirical profiling & synthetic artifact audit
│   ├── metric_definitions.md    # Mathematical KPI definitions & caveats
│   └── validation_report.md     # Raw vs. processed verification summary
├── notebooks/                   # Reserved for Phase 3 EDA
├── reports/
│   ├── profiling_summary.json   # Machine-readable audit outputs
│   ├── transformation_log.json  # Step-by-step cleaning lineage & SHA-256 checksums
│   └── validation_summary.json  # Automated parity assertions
├── sql/                         # Reserved for Phase 2 SQL implementation
├── dashboards/                  # Reserved for Phase 4 BI assets
├── src/
│   ├── profiling.py             # Task 1 & 2 profiling engine
│   ├── clean_data.py            # Task 3 deterministic cleaning pipeline
│   └── validate_data.py         # Task 5 verification & markdown report builder
├── tests/
│   └── test_cleaning_pipeline.py # Automated integrity & parity test suite
├── requirements.txt
└── README.md
```

---

## 3. Data Flow (Phase 1 Implementation)

```text
[data/raw/Extended_Employee_Performance_and_Productivity_Data.csv]  (Read-Only, 100k x 20)
        │
        ├──▶ src/profiling.py ──────▶ reports/profiling_summary.json
        │
        ├──▶ src/clean_data.py ─────▶ data/processed/employee_workforce_cleaned.csv (100k x 24)
        │                       └───▶ reports/transformation_log.json
        │
        └──▶ src/validate_data.py ──▶ reports/validation_summary.json
                                └───▶ docs/validation_report.md
```

## 4. Governance & Analytical Guardrails

1. **Raw Data Immutability:** `src/clean_data.py` verifies the SHA-256 digest of the raw CSV before and after execution and never writes to `data/raw/`.
2. **Non-Destructive Quality Flagging:** Synthetic cross-field anomalies (`flag_implausible_hire_age`, `flag_promo_at_zero_tenure`) are surfaced as boolean columns rather than silently dropped, preserving headcount parity (`100,000` rows) while allowing strict filtering in Phase 2 SQL views.
3. **Metric Integrity:** Downstream SQL and dashboard layers must label `resigned` proportions as **Cross-Sectional Resignation Share** (never "Annual Attrition Rate") and enforce sample-size notes on `years_at_company == 10` (`n = 44`).
