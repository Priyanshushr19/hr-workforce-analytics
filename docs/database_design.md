# Database Design Documentation (Phase 2 — MySQL 8)

**DDL Script:** [`sql/01_schema.sql`](../sql/01_schema.sql)  
**Target RDBMS:** MySQL 8.0+ (`utf8mb4`, InnoDB)  
**Source Input:** `data/processed/employee_workforce_cleaned.csv` (`100,000` rows, `24` columns)

---

## 1. Relational Model Overview

The schema consists of **3 physical tables** (`departments`, `job_roles`, `employees`) and **2 analytical views** (`vw_employee_workforce`, `vw_employee_plausible_cohort`).

```text
+------------------+           +-----------------------------+           +----------------------+
|   departments    |           |          employees          |           |      job_roles       |
+------------------+           +-----------------------------+           +----------------------+
| PK department_id |◄── 1 : N ─| PK employee_id              |─ N : 1 ──►| PK job_role_id       |
| UQ department_name           | FK department_id            |           | UQ job_title         |
+------------------+           | FK job_role_id              |           | base_monthly_salary  |
                               | gender, age, education_level|           +----------------------+
                               | hire_date, hire_year        |
                               | years_at_company, resigned  |
                               | performance_score           |
                               | monthly_salary              |
                               | work_hours_per_week, ...    |
                               | employee_satisfaction_score |
                               | flag_implausible_hire_age   |
                               | flag_promo_at_zero_tenure   |
                               +-----------------------------+
```

---

## 2. Table Specifications, Keys, and Grain

### 2.1 `departments`
- **Grain:** 1 row per organizational department (`9` rows).
- **Primary Key:** `department_id` (`SMALLINT UNSIGNED AUTO_INCREMENT`).
- **Unique Constraint:** `uq_departments_name (department_name)`.
- **Purpose:** Normalizes repeated department labels and provides a compact lookup table for department-level KPIs and referential integrity.

### 2.2 `job_roles`
- **Grain:** 1 row per standardized job title (`7` rows).
- **Primary Key:** `job_role_id` (`SMALLINT UNSIGNED AUTO_INCREMENT`).
- **Unique Constraint:** `uq_job_roles_title (job_title)`.
- **Attributes:** `job_title`, `base_monthly_salary` (`INT UNSIGNED`).
- **Purpose:** Encodes the Phase 1 finding that base pay is strictly role-governed (`Technician=3500`, `Analyst=4000`, `Specialist=4500`, `Developer=5000`, `Consultant=5500`, `Engineer=6000`, `Manager=6000`), enabling SQL compensation-multiplier validation (`monthly_salary / base_monthly_salary`).

### 2.3 `employees`
- **Grain:** 1 row per employee cross-sectional snapshot (`100,000` rows, inferred snapshot date `2024-09-04`).
- **Primary Key:** `employee_id` (`INT UNSIGNED`, matching source IDs `1..100,000`).
- **Foreign Keys:**
  - `fk_employees_department`: `department_id` → `departments(department_id)` (`ON UPDATE CASCADE ON DELETE RESTRICT`).
  - `fk_employees_job_role`: `job_role_id` → `job_roles(job_role_id)` (`ON UPDATE CASCADE ON DELETE RESTRICT`).
- **Relationships:**
  - `departments (1) ──▶ (N) employees`
  - `job_roles (1) ──▶ (N) employees`
- **Data Integrity Constraints:** `CHECK` constraints enforce valid `gender`, `education_level`, `age` (`18..100`), `performance_score` (`1..5`), `monthly_salary` (`> 0`), `remote_work_frequency` (`0, 25, 50, 75, 100`), and `employee_satisfaction_score` (`1.00..5.00`).
- **Analytical Indexes:** Composite indexes on `(department_id, resigned)`, `(job_role_id, resigned)`, `(hire_year)`, `(years_at_company)`, and `(performance_score, monthly_salary)`.

### 2.4 Analytical Views
- **`vw_employee_workforce`:** Joins `employees`, `departments`, and `job_roles` into a clean query layer over all `100,000` records.
- **`vw_employee_plausible_cohort`:** Filters out the two Phase 1 cross-field synthetic anomalies (`flag_implausible_hire_age = 0 AND flag_promo_at_zero_tenure = 0`) for sensitivity analyses without deleting source records.

---

## 3. Design Rationale (Why Not a Forced Star Schema or 1:1 Table Splits?)

1. **Same Entity Grain Across All Metrics:** Every attribute in the cleaned dataset—demographics (`age`, `gender`, `education_level`), employment status (`hire_date`, `years_at_company`, `resigned`), performance (`performance_score`, `projects_handled`), compensation (`monthly_salary`, `promotions`), and engagement (`employee_satisfaction_score`)—is measured **once per employee** in a static snapshot. There are no repeated monthly paystubs, no longitudinal review cycles, and no department transfer events.
2. **Avoiding Unnecessary Normalization:** Splitting `employees` into 1:1 tables (`employee_compensation`, `employee_performance`, `employment_status`) would create zero storage or modeling advantage while forcing unnecessary 1:1 joins across 100,000 rows on every analytical query.
3. **Why `departments` and `job_roles` Are Normalized:** Both are true 1:N reference entities (`9` and `7` rows) that prevent string anomalies, enforce referential integrity, and capture the role-level `base_monthly_salary` attribute that belongs at the `job_roles` grain rather than the `employees` grain.
4. **Extensibility:** If historical payroll or annual review feeds are introduced in future phases, `employee_compensation_history` and `performance_reviews` can be added as `1:N` child tables referencing `employees(employee_id)` without breaking existing tables.
