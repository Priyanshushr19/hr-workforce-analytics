-- ============================================================================
-- HR Workforce Analytics & Employee Retention Intelligence Platform
-- Phase 2: MySQL 8 Relational Schema Definition
-- Grain:
--   departments : 1 row per organizational department (9 rows)
--   job_roles   : 1 row per job title with base pay band (7 rows)
--   employees   : 1 row per employee cross-sectional snapshot (100,000 rows)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS hr_workforce_analytics
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE hr_workforce_analytics;

-- ----------------------------------------------------------------------------
-- 1. departments (1:N parent of employees)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS departments (
    department_id   SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    department_name VARCHAR(60)       NOT NULL,
    PRIMARY KEY (department_id),
    UNIQUE KEY uq_departments_name (department_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 2. job_roles (1:N parent of employees; stores verified deterministic base pay)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS job_roles (
    job_role_id         SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    job_title           VARCHAR(60)       NOT NULL,
    base_monthly_salary INT UNSIGNED      NOT NULL,
    PRIMARY KEY (job_role_id),
    UNIQUE KEY uq_job_roles_title (job_title),
    CONSTRAINT chk_job_roles_base_salary CHECK (base_monthly_salary > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 3. employees (1 row per employee snapshot as of inferred date 2024-09-04)
--    Combines employee demographics, employment status, compensation, and
--    work/performance metrics because all attributes share a 1:1 snapshot grain.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS employees (
    employee_id                 INT UNSIGNED      NOT NULL,
    department_id               SMALLINT UNSIGNED NOT NULL,
    job_role_id                 SMALLINT UNSIGNED NOT NULL,
    gender                      VARCHAR(20)       NOT NULL,
    age                         TINYINT UNSIGNED  NOT NULL,
    education_level             VARCHAR(30)       NOT NULL,
    hire_date                   DATE              NOT NULL,
    hire_year                   SMALLINT UNSIGNED NOT NULL,
    years_at_company            TINYINT UNSIGNED  NOT NULL,
    resigned                    BOOLEAN           NOT NULL,
    performance_score           TINYINT UNSIGNED  NOT NULL,
    monthly_salary              INT UNSIGNED      NOT NULL,
    work_hours_per_week         TINYINT UNSIGNED  NOT NULL,
    projects_handled            SMALLINT UNSIGNED NOT NULL,
    overtime_hours              SMALLINT UNSIGNED NOT NULL,
    sick_days                   TINYINT UNSIGNED  NOT NULL,
    remote_work_frequency       TINYINT UNSIGNED  NOT NULL,
    team_size                   TINYINT UNSIGNED  NOT NULL,
    training_hours              SMALLINT UNSIGNED NOT NULL,
    promotions                  TINYINT UNSIGNED  NOT NULL,
    employee_satisfaction_score DECIMAL(3, 2)     NOT NULL,
    implied_age_at_hire         TINYINT UNSIGNED  NOT NULL,
    flag_implausible_hire_age   BOOLEAN           NOT NULL,
    flag_promo_at_zero_tenure   BOOLEAN           NOT NULL,
    loaded_at                   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (employee_id),
    CONSTRAINT fk_employees_department
        FOREIGN KEY (department_id) REFERENCES departments (department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_employees_job_role
        FOREIGN KEY (job_role_id) REFERENCES job_roles (job_role_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_emp_gender
        CHECK (gender IN ('Female', 'Male', 'Other')),
    CONSTRAINT chk_emp_education
        CHECK (education_level IN ('High School', 'Bachelor', 'Master', 'PhD')),
    CONSTRAINT chk_emp_age
        CHECK (age BETWEEN 18 AND 100),
    CONSTRAINT chk_emp_performance
        CHECK (performance_score BETWEEN 1 AND 5),
    CONSTRAINT chk_emp_salary
        CHECK (monthly_salary > 0),
    CONSTRAINT chk_emp_remote
        CHECK (remote_work_frequency IN (0, 25, 50, 75, 100)),
    CONSTRAINT chk_emp_satisfaction
        CHECK (employee_satisfaction_score BETWEEN 1.00 AND 5.00),
    INDEX idx_emp_dept_resigned (department_id, resigned),
    INDEX idx_emp_role_resigned (job_role_id, resigned),
    INDEX idx_emp_hire_year (hire_year),
    INDEX idx_emp_years_company (years_at_company),
    INDEX idx_emp_perf_salary (performance_score, monthly_salary)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- Analytical Convenience Views
-- ----------------------------------------------------------------------------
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
WHERE flag_implausible_hire_age = 0
  AND flag_promo_at_zero_tenure = 0;
