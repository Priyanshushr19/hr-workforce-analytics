-- ============================================================================
-- HR Workforce Analytics & Employee Retention Intelligence Platform
-- Phase 2: 32 Business & Analytical MySQL 8 Queries
--
-- Conventions:
--   * Each query begins with `-- [QUERY: <query_id>]` for automated execution.
--   * Uses vw_employee_workforce / base tables in `hr_workforce_analytics`.
--   * Resigned proportions are explicitly named `resignation_share_pct`
--     (NOT annual attrition rate, because resignation_date does not exist).
--   * All denominators are protected with NULLIF(..., 0).
-- ============================================================================

-- ============================================================================
-- SECTION A: WORKFORCE OVERVIEW
-- ============================================================================

-- [QUERY: q01_workforce_summary_totals]
-- Business Question: What is the overall headcount, active vs. resigned split,
-- cross-sectional resignation share, total monthly payroll, and demographic profile?
-- Logic: Single-pass conditional aggregation over employees with NULLIF protection.
SELECT
    COUNT(*) AS total_employees,
    SUM(CASE WHEN resigned = 0 THEN 1 ELSE 0 END) AS active_employees,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_employees,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS overall_resignation_share_pct,
    SUM(monthly_salary) AS total_monthly_payroll,
    ROUND(AVG(monthly_salary), 2) AS avg_monthly_salary,
    ROUND(AVG(age), 2) AS avg_age,
    ROUND(AVG(years_at_company), 2) AS avg_years_at_company,
    ROUND(AVG(employee_satisfaction_score), 4) AS avg_satisfaction_score
FROM employees;

-- [QUERY: q02_workforce_by_department]
-- Business Question: How are headcount, active/resigned counts, workforce share,
-- and monthly payroll distributed across departments?
-- Logic: Joins employees to departments; uses window SUM() OVER () for exact share %.
SELECT
    d.department_name AS department,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    SUM(CASE WHEN e.resigned = 0 THEN 1 ELSE 0 END) AS active_count,
    SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    SUM(e.monthly_salary) AS total_monthly_payroll,
    ROUND(
        SUM(e.monthly_salary) * 100.0 / NULLIF(SUM(SUM(e.monthly_salary)) OVER (), 0),
        2
    ) AS payroll_share_pct
FROM employees AS e
INNER JOIN departments AS d
    ON e.department_id = d.department_id
GROUP BY d.department_id, d.department_name
ORDER BY headcount DESC, d.department_name ASC;

-- [QUERY: q03_workforce_by_job_role]
-- Business Question: How is the workforce distributed across job roles, and how does
-- actual average salary compare to each role's base monthly salary?
-- Logic: Aggregates employees per job_roles; calculates average uplift ratio above base pay.
SELECT
    j.job_title,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    j.base_monthly_salary,
    ROUND(AVG(e.monthly_salary), 2) AS avg_monthly_salary,
    ROUND(AVG(e.monthly_salary) / NULLIF(j.base_monthly_salary, 0), 4) AS avg_pay_multiplier
FROM employees AS e
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id
GROUP BY j.job_role_id, j.job_title, j.base_monthly_salary
ORDER BY avg_monthly_salary DESC, j.job_title ASC;

-- [QUERY: q04_demographic_distribution_gender_education]
-- Business Question: What is the workforce breakdown by gender and education level?
-- Logic: Groups by gender and education_level with window total percentage.
SELECT
    gender,
    education_level,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    ROUND(AVG(age), 2) AS avg_age,
    ROUND(AVG(monthly_salary), 2) AS avg_monthly_salary
FROM employees
WHERE gender IS NOT NULL
  AND education_level IS NOT NULL
GROUP BY gender, education_level
ORDER BY gender ASC, headcount DESC;

-- [QUERY: q05_demographic_age_bands_and_remote]
-- Business Question: How are employees distributed across age bands and remote-work tiers?
-- Logic: CASE WHEN age bucketing combined with remote_work_frequency grouping.
SELECT
    CASE
        WHEN age BETWEEN 22 AND 29 THEN '22-29'
        WHEN age BETWEEN 30 AND 39 THEN '30-39'
        WHEN age BETWEEN 40 AND 49 THEN '40-49'
        WHEN age >= 50 THEN '50-60'
        ELSE 'Other/Unknown'
    END AS age_band,
    remote_work_frequency,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct
FROM employees
GROUP BY age_band, remote_work_frequency
ORDER BY age_band ASC, remote_work_frequency ASC;

-- ============================================================================
-- SECTION B: RESIGNATION ANALYSIS
-- ============================================================================

-- [QUERY: q06_overall_resignation_share_and_plausible_comparison]
-- Business Question: Does excluding records with synthetic plausibility flags
-- (implied hire age < 18 or promotions at zero tenure) alter overall resignation share?
-- Logic: UNION ALL comparing full snapshot vs. strictly plausible subset.
SELECT
    'All Employees (Full Snapshot)' AS cohort_scope,
    COUNT(*) AS headcount,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 4) AS resignation_share_pct
FROM employees
UNION ALL
SELECT
    'Plausible Subset Only (Flags = 0)' AS cohort_scope,
    COUNT(*) AS headcount,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 4) AS resignation_share_pct
FROM employees
WHERE flag_implausible_hire_age = 0
  AND flag_promo_at_zero_tenure = 0;

-- [QUERY: q07_resignation_by_department]
-- Business Question: What is the cross-sectional resignation share per department,
-- and how many percentage points does each depart from the company baseline?
-- Logic: Computes department resignation share and compares against overall baseline via scalar window.
SELECT
    d.department_name AS department,
    COUNT(*) AS headcount,
    SUM(CASE WHEN e.resigned = 0 THEN 1 ELSE 0 END) AS active_count,
    SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct,
    ROUND(
        (SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0))
        - (SUM(SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END)) OVER () * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0)),
        4
    ) AS diff_vs_company_pp
FROM employees AS e
INNER JOIN departments AS d
    ON e.department_id = d.department_id
GROUP BY d.department_id, d.department_name
ORDER BY resignation_share_pct DESC, d.department_name ASC;

-- [QUERY: q08_resignation_by_job_role]
-- Business Question: What is the cross-sectional resignation share by job role?
-- Logic: Groups by job_roles with safe denominator and difference vs. overall share.
SELECT
    j.job_title,
    COUNT(*) AS headcount,
    SUM(CASE WHEN e.resigned = 0 THEN 1 ELSE 0 END) AS active_count,
    SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct,
    ROUND(
        (SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0))
        - (SUM(SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END)) OVER () * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0)),
        4
    ) AS diff_vs_company_pp
FROM employees AS e
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id
GROUP BY j.job_role_id, j.job_title
ORDER BY resignation_share_pct DESC, j.job_title ASC;

-- [QUERY: q09_resignation_by_work_hours_and_overtime]
-- Business Question: Does resignation share vary across weekly work-hour bands and overtime bands?
-- Logic: CASE WHEN bucketing for work_hours_per_week and overtime_hours with conditional counts.
SELECT
    CASE
        WHEN work_hours_per_week < 40 THEN '30-39 hrs/wk'
        WHEN work_hours_per_week BETWEEN 40 AND 49 THEN '40-49 hrs/wk'
        ELSE '50-60 hrs/wk'
    END AS weekly_hours_band,
    CASE
        WHEN overtime_hours = 0 THEN '0 hrs'
        WHEN overtime_hours BETWEEN 1 AND 14 THEN '1-14 hrs'
        ELSE '15-29 hrs'
    END AS overtime_band,
    COUNT(*) AS headcount,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees
GROUP BY weekly_hours_band, overtime_band
ORDER BY weekly_hours_band ASC, overtime_band ASC;

-- [QUERY: q10_resignation_by_demographics]
-- Business Question: How does cross-sectional resignation share vary by gender and education level?
-- Logic: Cross-tab aggregation across gender and education_level.
SELECT
    gender,
    education_level,
    COUNT(*) AS headcount,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees
GROUP BY gender, education_level
ORDER BY gender ASC, resignation_share_pct DESC;

-- [QUERY: q11_resignation_by_remote_work_frequency]
-- Business Question: How does resignation share compare across remote-work frequency levels?
-- Logic: Groups by remote_work_frequency (0, 25, 50, 75, 100) with mean satisfaction context.
SELECT
    remote_work_frequency,
    COUNT(*) AS headcount,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct,
    ROUND(AVG(employee_satisfaction_score), 4) AS avg_satisfaction_score
FROM employees
GROUP BY remote_work_frequency
ORDER BY remote_work_frequency ASC;

-- ============================================================================
-- SECTION C: COMPENSATION INTELLIGENCE
-- ============================================================================

-- [QUERY: q12_overall_salary_mean_and_median]
-- Business Question: What are the overall mean, exact median, min, max, and
-- standard deviation of monthly_salary across the workforce?
-- Logic: Uses ROW_NUMBER() and COUNT(*) OVER () CTE to compute exact median in MySQL 8.
WITH ranked_salaries AS (
    SELECT
        monthly_salary,
        ROW_NUMBER() OVER (ORDER BY monthly_salary ASC) AS rn,
        COUNT(*) OVER () AS total_cnt
    FROM employees
    WHERE monthly_salary IS NOT NULL
),
median_calc AS (
    SELECT ROUND(AVG(monthly_salary), 2) AS median_monthly_salary
    FROM ranked_salaries
    WHERE rn IN (FLOOR((total_cnt + 1) / 2), CEIL((total_cnt + 1) / 2))
)
SELECT
    COUNT(*) AS headcount,
    ROUND(AVG(e.monthly_salary), 2) AS mean_monthly_salary,
    m.median_monthly_salary,
    MIN(e.monthly_salary) AS min_monthly_salary,
    MAX(e.monthly_salary) AS max_monthly_salary,
    ROUND(STDDEV_SAMP(e.monthly_salary), 2) AS stddev_monthly_salary
FROM employees AS e
CROSS JOIN median_calc AS m
WHERE e.monthly_salary IS NOT NULL
GROUP BY m.median_monthly_salary;

-- [QUERY: q13_salary_distribution_by_role]
-- Business Question: What is the salary distribution (mean, exact median, min, max, std dev)
-- for each job role?
-- Logic: Partitioned ROW_NUMBER() median joined to role-level summary statistics.
WITH role_ranked AS (
    SELECT
        j.job_title,
        e.monthly_salary,
        ROW_NUMBER() OVER (PARTITION BY j.job_title ORDER BY e.monthly_salary ASC) AS rn,
        COUNT(*) OVER (PARTITION BY j.job_title) AS cnt
    FROM employees AS e
    INNER JOIN job_roles AS j
        ON e.job_role_id = j.job_role_id
    WHERE e.monthly_salary IS NOT NULL
),
role_medians AS (
    SELECT
        job_title,
        ROUND(AVG(monthly_salary), 2) AS median_monthly_salary
    FROM role_ranked
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY job_title
)
SELECT
    j.job_title,
    j.base_monthly_salary,
    COUNT(*) AS headcount,
    ROUND(AVG(e.monthly_salary), 2) AS mean_monthly_salary,
    rm.median_monthly_salary,
    MIN(e.monthly_salary) AS min_monthly_salary,
    MAX(e.monthly_salary) AS max_monthly_salary,
    ROUND(STDDEV_SAMP(e.monthly_salary), 2) AS stddev_monthly_salary
FROM employees AS e
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id
INNER JOIN role_medians AS rm
    ON j.job_title = rm.job_title
GROUP BY j.job_role_id, j.job_title, j.base_monthly_salary, rm.median_monthly_salary
ORDER BY mean_monthly_salary DESC, j.job_title ASC;

-- [QUERY: q14_salary_stayed_vs_resigned]
-- Business Question: How do mean and median salaries compare between active and
-- resigned employees, both overall and within each job role?
-- Logic: Partitioned median per (job_title, resigned) combined with group aggregates.
WITH status_ranked AS (
    SELECT
        j.job_title,
        e.resigned,
        e.monthly_salary,
        ROW_NUMBER() OVER (PARTITION BY j.job_title, e.resigned ORDER BY e.monthly_salary ASC) AS rn,
        COUNT(*) OVER (PARTITION BY j.job_title, e.resigned) AS cnt
    FROM employees AS e
    INNER JOIN job_roles AS j
        ON e.job_role_id = j.job_role_id
),
status_medians AS (
    SELECT
        job_title,
        resigned,
        ROUND(AVG(monthly_salary), 2) AS median_salary
    FROM status_ranked
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY job_title, resigned
)
SELECT
    j.job_title,
    CASE WHEN e.resigned = 1 THEN 'Resigned' ELSE 'Active' END AS employment_status,
    COUNT(*) AS headcount,
    ROUND(AVG(e.monthly_salary), 2) AS mean_monthly_salary,
    sm.median_salary AS median_monthly_salary
FROM employees AS e
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id
INNER JOIN status_medians AS sm
    ON j.job_title = sm.job_title
   AND e.resigned = sm.resigned
GROUP BY j.job_title, e.resigned, sm.median_salary
ORDER BY j.job_title ASC, e.resigned ASC;

-- [QUERY: q15_salary_quartile_analysis]
-- Business Question: Across salary quartiles (Q1–Q4), how do headcount, resignation share,
-- performance score, and satisfaction compare?
-- Logic: NTILE(4) ordered by monthly_salary, employee_id for deterministic bucketing.
WITH salary_quartiles AS (
    SELECT
        employee_id,
        monthly_salary,
        performance_score,
        employee_satisfaction_score,
        resigned,
        NTILE(4) OVER (ORDER BY monthly_salary ASC, employee_id ASC) AS salary_quartile
    FROM employees
    WHERE monthly_salary IS NOT NULL
)
SELECT
    CONCAT('Q', salary_quartile) AS salary_quartile_label,
    COUNT(*) AS headcount,
    MIN(monthly_salary) AS min_salary,
    MAX(monthly_salary) AS max_salary,
    ROUND(AVG(monthly_salary), 2) AS avg_salary,
    ROUND(AVG(performance_score), 3) AS avg_performance_score,
    ROUND(AVG(employee_satisfaction_score), 4) AS avg_satisfaction_score,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM salary_quartiles
GROUP BY salary_quartile
ORDER BY salary_quartile ASC;

-- [QUERY: q16_compensation_by_department]
-- Business Question: How do mean, median, and total monthly salary compare across departments?
-- Logic: Partitioned median per department + deviation from overall company mean salary.
WITH dept_ranked AS (
    SELECT
        d.department_name AS department,
        e.monthly_salary,
        ROW_NUMBER() OVER (PARTITION BY d.department_name ORDER BY e.monthly_salary ASC) AS rn,
        COUNT(*) OVER (PARTITION BY d.department_name) AS cnt
    FROM employees AS e
    INNER JOIN departments AS d
        ON e.department_id = d.department_id
),
dept_medians AS (
    SELECT
        department,
        ROUND(AVG(monthly_salary), 2) AS median_monthly_salary
    FROM dept_ranked
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY department
)
SELECT
    d.department_name AS department,
    COUNT(*) AS headcount,
    SUM(e.monthly_salary) AS total_monthly_payroll,
    ROUND(AVG(e.monthly_salary), 2) AS mean_monthly_salary,
    dm.median_monthly_salary,
    ROUND(
        AVG(e.monthly_salary)
        - (SUM(SUM(e.monthly_salary)) OVER () / NULLIF(SUM(COUNT(*)) OVER (), 0)),
        2
    ) AS diff_vs_company_mean
FROM employees AS e
INNER JOIN departments AS d
    ON e.department_id = d.department_id
INNER JOIN dept_medians AS dm
    ON d.department_name = dm.department
GROUP BY d.department_id, d.department_name, dm.median_monthly_salary
ORDER BY mean_monthly_salary DESC, d.department_name ASC;

-- [QUERY: q17_salary_formula_verification]
-- Business Question: Does every employee record follow the deterministic pay formula
-- monthly_salary = base_monthly_salary * (1 + 0.1 * performance_score)?
-- Logic: SQL audit comparing actual monthly_salary to expected formula per role & rating.
SELECT
    COUNT(*) AS total_rows_checked,
    SUM(
        CASE
            WHEN e.monthly_salary = ROUND(j.base_monthly_salary * (1 + 0.1 * e.performance_score))
            THEN 1 ELSE 0
        END
    ) AS exact_formula_matches,
    SUM(
        CASE
            WHEN e.monthly_salary <> ROUND(j.base_monthly_salary * (1 + 0.1 * e.performance_score))
            THEN 1 ELSE 0
        END
    ) AS formula_mismatches
FROM employees AS e
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id;

-- ============================================================================
-- SECTION D: TENURE AND CAREER
-- ============================================================================

-- [QUERY: q18_tenure_year_distribution]
-- Business Question: What is the headcount and resignation share by years_at_company?
-- Caveat: Bucket 10 has only 44 rows (single-day boundary artifact on 2014-09-07),
-- and years_at_company continues accruing to 2024-09-04 for resigned staff.
SELECT
    years_at_company,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 3) AS workforce_share_pct,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct,
    CASE
        WHEN COUNT(*) < 100 THEN 'Small-sample boundary artifact (n < 100)'
        ELSE 'Full-year bucket'
    END AS sample_size_note
FROM employees
GROUP BY years_at_company
ORDER BY years_at_company ASC;

-- [QUERY: q19_tenure_band_analysis]
-- Business Question: Grouping tenure into meaningful multi-year bands, how do headcount,
-- salary, and resignation share compare?
-- Logic: CASE WHEN tenure bands avoid single-day noise in years_at_company = 10.
SELECT
    CASE
        WHEN years_at_company BETWEEN 0 AND 1 THEN '0-1 yrs (Early)'
        WHEN years_at_company BETWEEN 2 AND 4 THEN '2-4 yrs (Mid)'
        WHEN years_at_company BETWEEN 5 AND 7 THEN '5-7 yrs (Experienced)'
        ELSE '8-10 yrs (Senior)'
    END AS tenure_band,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    ROUND(AVG(age), 2) AS avg_age,
    ROUND(AVG(monthly_salary), 2) AS avg_monthly_salary,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees
GROUP BY tenure_band
ORDER BY MIN(years_at_company) ASC;

-- [QUERY: q20_experience_comparison_stayed_vs_resigned]
-- Business Question: How do years_at_company and age compare between stayed and
-- resigned employees across departments?
-- Logic: Conditional averages by department comparing active vs. resigned employees.
SELECT
    d.department_name AS department,
    ROUND(AVG(CASE WHEN e.resigned = 0 THEN e.years_at_company END), 3) AS active_avg_years,
    ROUND(AVG(CASE WHEN e.resigned = 1 THEN e.years_at_company END), 3) AS resigned_avg_years,
    ROUND(
        AVG(CASE WHEN e.resigned = 1 THEN e.years_at_company END)
        - AVG(CASE WHEN e.resigned = 0 THEN e.years_at_company END),
        3
    ) AS tenure_diff_resigned_minus_active,
    ROUND(AVG(CASE WHEN e.resigned = 0 THEN e.age END), 2) AS active_avg_age,
    ROUND(AVG(CASE WHEN e.resigned = 1 THEN e.age END), 2) AS resigned_avg_age
FROM employees AS e
INNER JOIN departments AS d
    ON e.department_id = d.department_id
GROUP BY d.department_id, d.department_name
ORDER BY d.department_name ASC;

-- [QUERY: q21_promotion_analysis_and_zero_tenure_audit]
-- Business Question: How do promotions relate to salary and resignation share,
-- separating zero-tenure anomalies (years_at_company = 0) from tenured staff?
-- Logic: Audits promotions across tenure plausibility groups.
SELECT
    CASE
        WHEN years_at_company = 0 THEN 'Zero Tenure (years_at_company = 0)'
        ELSE 'Tenured (years_at_company >= 1)'
    END AS tenure_group,
    promotions,
    COUNT(*) AS headcount,
    ROUND(AVG(monthly_salary), 2) AS avg_monthly_salary,
    ROUND(AVG(performance_score), 3) AS avg_performance_score,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees
GROUP BY tenure_group, promotions
ORDER BY tenure_group ASC, promotions ASC;

-- [QUERY: q22_hire_cohort_comparisons]
-- Business Question: What is the headcount and cumulative resignation share per hire_year cohort?
-- Limitation: Cohorts 2014 and 2024 are partial calendar years (Sep–Dec 2014; Jan–Sep 2024),
-- and absence of resignation_date prevents calculating annualized cohort attrition curves.
SELECT
    hire_year,
    MIN(hire_date) AS earliest_hire_date,
    MAX(hire_date) AS latest_hire_date,
    COUNT(*) AS cohort_headcount,
    SUM(CASE WHEN resigned = 0 THEN 1 ELSE 0 END) AS active_count,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS cumulative_resignation_share_pct
FROM employees
GROUP BY hire_year
ORDER BY hire_year ASC;

-- [QUERY: q23_implausible_hire_age_audit]
-- Business Question: How many employees have an implied age at hire under 18
-- (age - years_at_company < 18), and how are they distributed by hire year?
-- Logic: Summarizes flagged synthetic age-tenure inconsistencies by hire_year.
SELECT
    hire_year,
    COUNT(*) AS total_cohort_rows,
    SUM(CASE WHEN flag_implausible_hire_age = 1 THEN 1 ELSE 0 END) AS implausible_hire_age_count,
    ROUND(
        SUM(CASE WHEN flag_implausible_hire_age = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        2
    ) AS implausible_share_pct,
    MIN(implied_age_at_hire) AS min_implied_hire_age
FROM employees
GROUP BY hire_year
ORDER BY hire_year ASC;

-- ============================================================================
-- SECTION E: SATISFACTION AND PERFORMANCE
-- ============================================================================

-- [QUERY: q24_satisfaction_stayed_vs_resigned]
-- Business Question: How do satisfaction scores (mean, median, and score bands)
-- compare between active and resigned employees?
-- Logic: Banded conditional counts showing resignation share across satisfaction tiers.
SELECT
    CASE
        WHEN employee_satisfaction_score < 2.00 THEN '1.00-1.99 (Low)'
        WHEN employee_satisfaction_score < 3.00 THEN '2.00-2.99 (Below Avg)'
        WHEN employee_satisfaction_score < 4.00 THEN '3.00-3.99 (Above Avg)'
        ELSE '4.00-5.00 (High)'
    END AS satisfaction_band,
    COUNT(*) AS headcount,
    SUM(CASE WHEN resigned = 0 THEN 1 ELSE 0 END) AS active_count,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct,
    ROUND(AVG(employee_satisfaction_score), 4) AS mean_satisfaction
FROM employees
WHERE employee_satisfaction_score IS NOT NULL
GROUP BY satisfaction_band
ORDER BY MIN(employee_satisfaction_score) ASC;

-- [QUERY: q25_performance_score_distribution]
-- Business Question: How are employees distributed across performance scores (1–5),
-- and how do salary, satisfaction, and resignation share change across tiers?
-- Logic: Aggregates across discrete performance_score tiers with window share %.
SELECT
    performance_score,
    COUNT(*) AS headcount,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    ROUND(AVG(monthly_salary), 2) AS avg_monthly_salary,
    ROUND(AVG(employee_satisfaction_score), 4) AS avg_satisfaction_score,
    ROUND(AVG(projects_handled), 2) AS avg_projects_handled,
    SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees
GROUP BY performance_score
ORDER BY performance_score ASC;

-- [QUERY: q26_training_hours_vs_performance]
-- Business Question: Is higher training volume associated with higher performance scores,
-- projects handled, or promotion counts?
-- Logic: Groups training_hours into 4 quartile-like 25-hour bins.
SELECT
    CASE
        WHEN training_hours BETWEEN 0 AND 24 THEN '00-24 hrs'
        WHEN training_hours BETWEEN 25 AND 49 THEN '25-49 hrs'
        WHEN training_hours BETWEEN 50 AND 74 THEN '50-74 hrs'
        ELSE '75-99 hrs'
    END AS training_hours_band,
    COUNT(*) AS headcount,
    ROUND(AVG(performance_score), 4) AS avg_performance_score,
    ROUND(AVG(projects_handled), 2) AS avg_projects_handled,
    ROUND(AVG(promotions), 4) AS avg_promotions,
    ROUND(
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees
GROUP BY training_hours_band
ORDER BY training_hours_band ASC;

-- [QUERY: q27_department_satisfaction_and_workload]
-- Business Question: How do satisfaction scores, weekly hours, overtime, and sick days
-- compare across departments?
-- Logic: Joins employees to departments; computes exact median satisfaction alongside averages.
WITH sat_ranked AS (
    SELECT
        d.department_name AS department,
        e.employee_satisfaction_score,
        ROW_NUMBER() OVER (
            PARTITION BY d.department_name
            ORDER BY e.employee_satisfaction_score ASC
        ) AS rn,
        COUNT(*) OVER (PARTITION BY d.department_name) AS cnt
    FROM employees AS e
    INNER JOIN departments AS d
        ON e.department_id = d.department_id
),
sat_medians AS (
    SELECT
        department,
        ROUND(AVG(employee_satisfaction_score), 3) AS median_satisfaction
    FROM sat_ranked
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY department
)
SELECT
    d.department_name AS department,
    COUNT(*) AS headcount,
    ROUND(AVG(e.employee_satisfaction_score), 4) AS mean_satisfaction,
    sm.median_satisfaction,
    ROUND(AVG(e.work_hours_per_week), 2) AS avg_work_hours_per_week,
    ROUND(AVG(e.overtime_hours), 2) AS avg_overtime_hours,
    ROUND(AVG(e.sick_days), 2) AS avg_sick_days
FROM employees AS e
INNER JOIN departments AS d
    ON e.department_id = d.department_id
INNER JOIN sat_medians AS sm
    ON d.department_name = sm.department
GROUP BY d.department_id, d.department_name, sm.median_satisfaction
ORDER BY mean_satisfaction DESC, d.department_name ASC;

-- ============================================================================
-- SECTION F: ADVANCED SQL
-- ============================================================================

-- [QUERY: q28_department_role_matrix_cte_conditional_agg]
-- Business Question: Within each department and job role cell, how does headcount
-- and resignation share compare to the parent department's overall resignation share?
-- Concepts: Multi-CTE, conditional aggregation, and window benchmark comparison.
WITH dept_role_stats AS (
    SELECT
        d.department_name AS department,
        j.job_title,
        COUNT(*) AS cell_headcount,
        SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) AS cell_resigned
    FROM employees AS e
    INNER JOIN departments AS d
        ON e.department_id = d.department_id
    INNER JOIN job_roles AS j
        ON e.job_role_id = j.job_role_id
    GROUP BY d.department_name, j.job_title
),
with_dept_totals AS (
    SELECT
        department,
        job_title,
        cell_headcount,
        cell_resigned,
        ROUND(cell_resigned * 100.0 / NULLIF(cell_headcount, 0), 2) AS cell_resignation_share_pct,
        ROUND(
            SUM(cell_resigned) OVER (PARTITION BY department) * 100.0
            / NULLIF(SUM(cell_headcount) OVER (PARTITION BY department), 0),
            2
        ) AS dept_resignation_share_pct
    FROM dept_role_stats
)
SELECT
    department,
    job_title,
    cell_headcount,
    cell_resigned,
    cell_resignation_share_pct,
    dept_resignation_share_pct,
    ROUND(cell_resignation_share_pct - dept_resignation_share_pct, 2) AS diff_vs_dept_pp
FROM with_dept_totals
ORDER BY department ASC, job_title ASC;

-- [QUERY: q29_salary_ranking_dense_rank_and_row_number]
-- Business Question: How do departments rank by average salary (RANK / DENSE_RANK),
-- and which 3 employee records represent the top salary profiles per department (ROW_NUMBER)?
-- Concepts: CTE + RANK() + DENSE_RANK() + ROW_NUMBER() top-N per partition.
WITH dept_salary_ranks AS (
    SELECT
        d.department_id,
        d.department_name AS department,
        ROUND(AVG(e.monthly_salary), 2) AS dept_avg_salary,
        RANK() OVER (ORDER BY AVG(e.monthly_salary) DESC) AS salary_rank,
        DENSE_RANK() OVER (ORDER BY AVG(e.monthly_salary) DESC) AS salary_dense_rank
    FROM employees AS e
    INNER JOIN departments AS d
        ON e.department_id = d.department_id
    GROUP BY d.department_id, d.department_name
),
top_emp_per_dept AS (
    SELECT
        e.department_id,
        e.employee_id,
        j.job_title,
        e.performance_score,
        e.monthly_salary,
        ROW_NUMBER() OVER (
            PARTITION BY e.department_id
            ORDER BY e.monthly_salary DESC, e.performance_score DESC, e.employee_id ASC
        ) AS dept_emp_rn
    FROM employees AS e
    INNER JOIN job_roles AS j
        ON e.job_role_id = j.job_role_id
)
SELECT
    dsr.salary_rank,
    dsr.salary_dense_rank,
    dsr.department,
    dsr.dept_avg_salary,
    t.dept_emp_rn,
    t.employee_id,
    t.job_title,
    t.performance_score,
    t.monthly_salary
FROM dept_salary_ranks AS dsr
INNER JOIN top_emp_per_dept AS t
    ON dsr.department_id = t.department_id
WHERE t.dept_emp_rn <= 3
ORDER BY dsr.salary_rank ASC, t.dept_emp_rn ASC;

-- [QUERY: q30_above_role_avg_salary_subquery_and_window]
-- Business Question: Do employees earning above their own job role's average salary
-- resign at a different share than peers earning at or below their role average?
-- Concepts: Correlated/scalar subquery benchmark + CASE WHEN classification.
SELECT
    j.job_title,
    CASE
        WHEN e.monthly_salary > role_avg.avg_role_salary THEN 'Above Role Mean'
        ELSE 'At or Below Role Mean'
    END AS relative_pay_tier,
    COUNT(*) AS headcount,
    ROUND(AVG(e.monthly_salary), 2) AS avg_monthly_salary,
    SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
    ROUND(
        SUM(CASE WHEN e.resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
        4
    ) AS resignation_share_pct
FROM employees AS e
INNER JOIN job_roles AS j
    ON e.job_role_id = j.job_role_id
INNER JOIN (
    SELECT
        job_role_id,
        AVG(monthly_salary) AS avg_role_salary
    FROM employees
    GROUP BY job_role_id
) AS role_avg
    ON e.job_role_id = role_avg.job_role_id
GROUP BY j.job_title, relative_pay_tier
ORDER BY j.job_title ASC, relative_pay_tier ASC;

-- [QUERY: q31_hire_cohort_lag_lead_trends]
-- Business Question: Across chronological hire_year cohorts (2014–2024), how do
-- cohort headcount and cumulative resignation share change compared to the prior and next year?
-- Concepts: CTE + LAG() + LEAD() + cumulative running SUM() OVER (ORDER BY hire_year).
WITH cohort_summary AS (
    SELECT
        hire_year,
        COUNT(*) AS cohort_headcount,
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
        ROUND(
            SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
            4
        ) AS cohort_resignation_share_pct
    FROM employees
    GROUP BY hire_year
)
SELECT
    hire_year,
    cohort_headcount,
    SUM(cohort_headcount) OVER (ORDER BY hire_year ASC) AS cumulative_hires,
    LAG(cohort_headcount) OVER (ORDER BY hire_year ASC) AS prev_year_headcount,
    cohort_headcount - LAG(cohort_headcount) OVER (ORDER BY hire_year ASC) AS yoy_headcount_delta,
    cohort_resignation_share_pct,
    LAG(cohort_resignation_share_pct) OVER (ORDER BY hire_year ASC) AS prev_year_resignation_share_pct,
    LEAD(cohort_resignation_share_pct) OVER (ORDER BY hire_year ASC) AS next_year_resignation_share_pct,
    ROUND(
        cohort_resignation_share_pct - LAG(cohort_resignation_share_pct) OVER (ORDER BY hire_year ASC),
        4
    ) AS yoy_resignation_share_diff_pp
FROM cohort_summary
ORDER BY hire_year ASC;

-- [QUERY: q32_workload_ntile_quintiles_and_lag]
-- Business Question: Comparing workload quintiles (weekly + overtime hours via NTILE(5)),
-- how do satisfaction and resignation share compare across tiers and vs. the prior quintile?
-- Concepts: Multiple CTEs, NTILE(5), DENSE_RANK(), and LAG().
WITH workload_quintiles AS (
    SELECT
        NTILE(5) OVER (ORDER BY (work_hours_per_week + overtime_hours) ASC, employee_id ASC) AS workload_quintile,
        work_hours_per_week + overtime_hours AS combined_hours_proxy,
        employee_satisfaction_score,
        resigned
    FROM employees
),
quintile_summary AS (
    SELECT
        workload_quintile,
        COUNT(*) AS headcount,
        MIN(combined_hours_proxy) AS min_combined_hours,
        MAX(combined_hours_proxy) AS max_combined_hours,
        ROUND(AVG(employee_satisfaction_score), 4) AS avg_satisfaction_score,
        SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) AS resigned_count,
        ROUND(
            SUM(CASE WHEN resigned = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0),
            4
        ) AS resignation_share_pct
    FROM workload_quintiles
    GROUP BY workload_quintile
)
SELECT
    workload_quintile,
    headcount,
    min_combined_hours,
    max_combined_hours,
    avg_satisfaction_score,
    resigned_count,
    resignation_share_pct,
    LAG(resignation_share_pct) OVER (ORDER BY workload_quintile ASC) AS prev_quintile_resignation_share_pct,
    DENSE_RANK() OVER (ORDER BY resignation_share_pct DESC) AS resignation_share_rank
FROM quintile_summary
ORDER BY workload_quintile ASC;
