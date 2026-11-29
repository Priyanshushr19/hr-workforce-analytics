# Inferential Statistical Analysis Report — Phase 3

**Notebook Executed:** [`notebooks/03_statistical_analysis.ipynb`](../notebooks/03_statistical_analysis.ipynb)  
**Libraries:** `SciPy 1.18.1` & `Statsmodels 0.15.0`  
**Machine-Readable Summary:** [`reports/statistical_summary.json`](statistical_summary.json)

---

## 1. Objective & Verification Verdict

This analysis independently tests whether `resigned` (`10,010` True vs. `89,990` False) exhibits any statistically significant or practically meaningful relationship with recorded predictors. **Verdict: Confirmed.** Resignation is statistically independent of every recorded predictor after multiple-testing correction, and a full 32-parameter logistic regression confirms zero multivariable predictive signal.

---

## 2. Summary of Parametric & Non-Parametric Tests (Active vs. Resigned)

- **Welch's t-tests (13 numeric features) & Mann-Whitney U tests:**
  - `12` of `13` numeric predictors show unadjusted $p > 0.26$ under both Welch's $t$-test and Mann-Whitney $U$ test, with near-zero effect sizes (`|Cohen's d| <= 0.0117`, `|rank-biserial r| <= 0.0068`).
  - Only `remote_work_frequency` shows an unadjusted $p < 0.05$: `mean_diff = +0.8486` (on a `0`–`100` scale), `95% CI [+0.1222, +1.5750]`, Welch $t = 2.2900$ (raw $p = 0.0220$), Mann-Whitney raw $p = 0.0227$, Cohen's $d = 0.02401$, rank-biserial $r = -0.01358$.
- **Chi-square tests of independence (9 categorical/discrete features):**
  - All `9` features yield raw $p > 0.07$ (`department` $p = 0.3274$, `job_title` $p = 0.8435$, `gender` $p = 0.8523$, `education_level` $p = 0.9068$, `performance_score` $p = 0.5258$, `remote_work_frequency` $p = 0.0735$, `promotions` $p = 0.9690$, `years_at_company` $p = 0.2284$, `hire_year` $p = 0.2941$), with Cramér's $V \le 0.01136$.
  - Note: For `years_at_company`, `min_expected_cell = 4.4` due to bucket `10` (`n = 44`), still consistent with independence.

---

## 3. Correlations & Structural Dependence

- **Correlations with `resigned`:** All 13 numeric predictors have `|Pearson r| <= 0.0072` and `|Spearman rho| <= 0.0072`.
- **Structural Pairs Checked:**
  - `performance_score` vs. `monthly_salary`: Pearson $r = 0.51003$ (`95% CI [0.50543, 0.51461]`, $p < 10^{-300}$), Spearman $\rho = 0.47776$.
  - `work_hours_per_week` vs. `overtime_hours`: Pearson $r = 0.00579$ ($p = 0.0672$).
  - `age` vs. `years_at_company`: Pearson $r = 0.00008$ ($p = 0.9803$).

---

## 4. Multiple-Testing Correction (22 Univariate Tests vs. `resigned`)

| Adjustment Method | Tests with $p < 0.05$ | Lowest Adjusted $p$-Value (`remote_work_frequency`) | Second Lowest (`remote_work_frequency` $\chi^2$) |
|---|---:|---:|---:|
| Unadjusted (Raw) | `1 / 22` | `0.0220` | `0.0735` |
| **Benjamini-Hochberg FDR** | **`0 / 22`** | **`0.4849`** | **`0.8089`** |
| **Bonferroni** | **`0 / 22`** | **`0.4849`** | **`1.0000`** |

Under 22 independent null tests at $\alpha = 0.05$, seeing 1 raw $p < 0.05$ is expected by chance ($1 - 0.95^{22} \approx 67.6\%$ probability). Multiple-testing correction eliminates this false positive cleanly.

---

## 5. Multivariable Logistic Regression Audit (`statsmodels.formula.api.logit`)

- **Specification:** `resigned_int ~ C(department) + C(job_title) + C(gender) + C(education_level) + 12 continuous/ordinal features` (`32` parameters, `N = 100,000`).
- **Result:** McFadden Pseudo-$R^2 = 0.000341$, Likelihood Ratio Test $\chi^2 = 22.1856$, **$p = 0.8771$**.
- **Conclusion:** Even jointly across all features, the model cannot outperform an intercept-only constant (`10.01%`) baseline.

---

## 6. Statistical Significance vs. Practical Importance vs. Causation

1. **Statistical Significance:** **Zero** features remain statistically significant after Benjamini-Hochberg FDR or Bonferroni correction ($p_{\text{adj}} \ge 0.4849$).
2. **Practical Importance:** Even unadjusted `remote_work_frequency` exhibits Cohen's $d = 0.024$ (`< 0.2` "small" threshold by an order of magnitude) and a `0.85`-point difference on a `0`–`100` scale—operationally negligible.
3. **Causation:** Cross-sectional synthetic data generated with independent marginal draws cannot establish causal retention drivers.
