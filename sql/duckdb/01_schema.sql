-- ============================================================================
-- HR Workforce Analytics & Employee Retention Intelligence Platform
-- Phase 2 (Local DuckDB Runtime): Relational Schema Definition
--
-- Adapted from MySQL 8 reference schema (sql/01_schema.sql).
-- Key DuckDB syntax adaptations:
--   * Removed MySQL-only CREATE DATABASE / USE / ENGINE / CHARSET / COLLATE.
--   * Replaced TINYINT/SMALLINT/INT UNSIGNED and AUTO_INCREMENT with INTEGER.
--   * Replaced MySQL inline INDEX definitions with CREATE INDEX statements.
--   * Preserved exact table grain, foreign keys, CHECK constraints, and views.
-- ============================================================================

CREATE TABLE IF NOT EXISTS departments (
    department_id   INTEGER     PRIMARY KEY,
    department_name VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS job_roles (
    job_role_id         INTEGER     PRIMARY KEY,
    job_title           VARCHAR(60) NOT NULL UNIQUE,
    base_monthly_salary INTEGER     NOT NULL CHECK (base_monthly_salary > 0)
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id                 INTEGER       PRIMARY KEY,
    department_id               INTEGER       NOT NULL REFERENCES departments (department_id),
    job_role_id                 INTEGER       NOT NULL REFERENCES job_roles (job_role_id),
    gender                      VARCHAR(20)   NOT NULL CHECK (gender IN ('Female', 'Male', 'Other')),
    age                         INTEGER       NOT NULL CHECK (age BETWEEN 18 AND 100),
    education_level             VARCHAR(30)   NOT NULL CHECK (education_level IN ('High School', 'Bachelor', 'Master', 'PhD')),
    hire_date                   DATE          NOT NULL,
    hire_year                   INTEGER       NOT NULL,
    years_at_company            INTEGER       NOT NULL,
    resigned                    BOOLEAN       NOT NULL,
    performance_score           INTEGER       NOT NULL CHECK (performance_score BETWEEN 1 AND 5),
    monthly_salary              INTEGER       NOT NULL CHECK (monthly_salary > 0),
    work_hours_per_week         INTEGER       NOT NULL,
    projects_handled            INTEGER       NOT NULL,
    overtime_hours              INTEGER       NOT NULL,
    sick_days                   INTEGER       NOT NULL,
    remote_work_frequency       INTEGER       NOT NULL CHECK (remote_work_frequency IN (0, 25, 50, 75, 100)),
    team_size                   INTEGER       NOT NULL,
    training_hours              INTEGER       NOT NULL,
    promotions                  INTEGER       NOT NULL,
    employee_satisfaction_score DECIMAL(3, 2) NOT NULL CHECK (employee_satisfaction_score BETWEEN 1.00 AND 5.00),
    implied_age_at_hire         INTEGER       NOT NULL,
    flag_implausible_hire_age   BOOLEAN       NOT NULL,
    flag_promo_at_zero_tenure   BOOLEAN       NOT NULL,
    loaded_at                   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_emp_dept_resigned ON employees (department_id, resigned);
CREATE INDEX IF NOT EXISTS idx_emp_role_resigned ON employees (job_role_id, resigned);
CREATE INDEX IF NOT EXISTS idx_emp_hire_year ON employees (hire_year);
CREATE INDEX IF NOT EXISTS idx_emp_years_company ON employees (years_at_company);
CREATE INDEX IF NOT EXISTS idx_emp_perf_salary ON employees (performance_score, monthly_salary);

CREATE OR REPLACE VIEW vw_employee_workforce AS
SELECT
    e.employee_id,
    d.department_name AS department,
    j.job_title,
    j.base_monthly_salary,
    e.gender,
    e.age,
    e.education_level,
    e.hire_date,
    e.hire_year,
    e.years_at_company,
    e.resigned,
    e.performance_score,
    e.monthly_salary,
    e.work_hours_per_week,
    e.projects_handled,
    e.overtime_hours,
    e.sick_days,
    e.remote_work_frequency,
    e.team_size,
    e.training_hours,
    e.promotions,
    e.employee_satisfaction_score,
    e.implied_age_at_hire,
    e.flag_implausible_hire_age,
    e.flag_promo_at_zero_tenure
FROM employees AS e
INNER JOIN departments AS d
    ON e.department_id = d.department_id
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id;

CREATE OR REPLACE VIEW vw_employee_plausible_cohort AS
SELECT *
FROM vw_employee_workforce
WHERE flag_implausible_hire_age = FALSE
  AND flag_promo_at_zero_tenure = FALSE;
