# Phase 2 SQL vs. Pandas KPI Reconciliation Report

**SQL Engine Executed:** DuckDB 2.0.1
**Overall Reconciliation Status:** PASSED

## 1. Overall KPI Parity

| Metric | Pandas Ground Truth | DuckDB 2.0.1 Result | Match |
|---|---:|---:|---|
| Total Employees | 100,000 | 100,000 | True |
| Resigned Employees | 10,010 | 10,010 | True |
| Overall Resignation Share (%) | 10.01 | 10.01 | True |
| Mean Monthly Salary | 6403.21 | 6403.21 | True |
| Median Monthly Salary | 6500.00 | 6500.00 | True |

## 2. Department-Level Parity

| Department | Headcount (PD / SQL) | Resigned (PD / SQL) | Share % (PD / SQL) | Mean Salary (PD / SQL) | Match |
|---|---:|---:|---:|---:|---|
| Customer Support | 11,116 / 11,116 | 1,098 / 1,098 | 9.8777 / 9.8777 | 6403.88 / 6403.88 | True |
| Engineering | 10,956 / 10,956 | 1,057 / 1,057 | 9.6477 / 9.6477 | 6417.25 / 6417.25 | True |
| Finance | 11,200 / 11,200 | 1,180 / 1,180 | 10.5357 / 10.5357 | 6398.58 / 6398.58 | True |
| HR | 10,960 / 10,960 | 1,125 / 1,125 | 10.2646 / 10.2646 | 6400.36 / 6400.36 | True |
| IT | 11,131 / 11,131 | 1,064 / 1,064 | 9.5589 / 9.5589 | 6414.60 / 6414.60 | True |
| Legal | 11,118 / 11,118 | 1,136 / 1,136 | 10.2177 / 10.2177 | 6391.28 / 6391.28 | True |
| Marketing | 11,216 / 11,216 | 1,125 / 1,125 | 10.0303 / 10.0303 | 6377.86 / 6377.86 | True |
| Operations | 11,181 / 11,181 | 1,121 / 1,121 | 10.0259 / 10.0259 | 6412.31 / 6412.31 | True |
| Sales | 11,122 / 11,122 | 1,104 / 1,104 | 9.9263 / 9.9263 | 6413.15 / 6413.15 | True |
