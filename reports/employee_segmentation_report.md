# Employee Segmentation Report — Phase 3

**Notebook Executed:** [`notebooks/02_employee_segmentation.ipynb`](../notebooks/02_employee_segmentation.ipynb)  
**Machine-Readable Summary:** [`reports/segmentation_summary.json`](segmentation_summary.json)

---

## 1. Segmentation Methodology & Guardrails

All segments were built from deterministic, business-interpretable rules without inventing heuristic employee risk scores or predictive classifications. Every segment includes headcount ($n$), workforce share (%), cross-sectional resignation share (%), and **95% Wilson confidence intervals**.

---

## 2. Segment Summary Highlights

### 2.1 Age-Group Segments
| Segment | Headcount | Workforce Share | Resignation Share | 95% Wilson CI | Mean Salary |
|---|---:|---:|---:|---|---:|
| `22-29 (Early Career)` | 20,492 | 20.49% | 9.84% | `[9.44%, 10.26%]` | 6,400.38 |
| `30-39 (Mid Career)` | 25,465 | 25.46% | 9.94% | `[9.58%, 10.31%]` | 6,399.79 |
| `40-49 (Experienced)` | 25,710 | 25.71% | 10.11% | `[9.75%, 10.48%]` | 6,404.70 |
| `50-60 (Late Career)` | 28,333 | 28.33% | 10.10% | `[9.76%, 10.46%]` | 6,406.98 |

### 2.2 Tenure Bands (Absorbing Year-10 Boundary Artifact)
| Segment | Headcount | Workforce Share | Resignation Share | 95% Wilson CI | Mean Salary |
|---|---:|---:|---:|---|---:|
| `0-1 yrs (New Hire)` | 20,101 | 20.10% | 10.11% | `[9.70%, 10.54%]` | 6,395.88 |
| `2-4 yrs (Developing)` | 30,310 | 30.31% | 9.97% | `[9.63%, 10.31%]` | 6,410.24 |
| `5-7 yrs (Established)` | 29,852 | 29.85% | 9.86% | `[9.53%, 10.21%]` | 6,404.43 |
| `8-10 yrs (Long-Tenured)` | 19,737 | 19.74% | 10.19% | `[9.78%, 10.62%]` | 6,398.05 |

### 2.3 Compensation Bands
| Segment | Headcount | Workforce Share | Resignation Share | 95% Wilson CI | Mean Salary |
|---|---:|---:|---:|---|---:|
| `<5,000 (Lower)` | 20,129 | 20.13% | 10.14% | `[9.73%, 10.56%]` | 4,521.41 |
| `5,000-6,499 (Lower-Mid)` | 28,563 | 28.56% | 9.91% | `[9.57%, 10.26%]` | 5,715.33 |
| `6,500-7,799 (Upper-Mid)` | 31,260 | 31.26% | 10.06% | `[9.74%, 10.40%]` | 6,978.45 |
| `>=7,800 (High)` | 20,048 | 20.05% | 9.94% | `[9.53%, 10.36%]` | 8,375.72 |

### 2.4 Performance, Satisfaction & Workload Segments
- **Performance Groups (1–5):** Each tier holds `~20.0%` of employees (`19,928`–`20,120`); resignation share ranges from `9.70%` (Score 5, CI `[9.30%, 10.12%]`) to `10.19%` (Score 4, CI `[9.77%, 10.61%]`). Mean salary rises strictly with score (`5,422.23` → `7,397.67`).
- **Satisfaction Groups:** Each band holds `24.65%`–`25.31%` of headcount; resignation share stays flat from `9.90%` (`4.00–5.00 High`) to `10.09%` (`3.00–3.99 Above Avg`).
- **Workload Segments:** `Elevated (50+ wk or 15+ OT)` is the largest group (`49,770` / `49.77%`, resignation `10.19%`, CI `[9.93%, 10.46%]`), while `Heavy (50+ wk & 15+ OT)` (`17,798` / `17.80%`) has `9.95%` (CI `[9.52%, 10.40%]`), `Balanced` (`16,034`) has `9.77%`, and `Light` (`16,398`) has `9.77%`.
- **Departments & Job Roles:** Department resignation shares range from `9.56%` (`IT`, CI `[9.03%, 10.12%]`) to `10.54%` (`Finance`, CI `[9.98%, 11.12%]`). Role resignation shares range from `9.80%` (`Engineer`, CI `[9.32%, 10.30%]`) to `10.26%` (`Manager`, CI `[9.78%, 10.77%]`).

---

## 3. Interpretation

Every single segment's **95% Wilson confidence interval overlaps the `10.01%` company baseline**. Differences across segments reflect sampling variation rather than true retention risk differentiation, confirming that predictive retention risk tiers should **not** be fabricated on this dataset.
