"""Build the Phase 3 Excel workbook: excel/HR_Workforce_Analytics.xlsx.

Generates 9 professionally formatted worksheets with Excel Tables, live formulas
referencing the 100,000-row Cleaned Employee Data table, _xlfn.XLOOKUP examples,
native Excel charts, and explicit PivotTable / Power Query instructions.
"""

from __future__ import annotations

import json
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

PROCESSED_CSV_PATH = Path("data/processed/employee_workforce_cleaned.csv")
STAT_JSON_PATH = Path("reports/statistical_summary.json")
SEG_JSON_PATH = Path("reports/segmentation_summary.json")
OUT_XLSX_PATH = Path("excel/HR_Workforce_Analytics.xlsx")

NAVY_FILL = PatternFill("solid", fgColor="1F4E78")
SUBHEADER_FILL = PatternFill("solid", fgColor="2F5597")
ACCENT_FILL = PatternFill("solid", fgColor="D9E1F2")
CARD_FILL = PatternFill("solid", fgColor="EDF2F8")
NOTE_FILL = PatternFill("solid", fgColor="FFF2CC")

TITLE_FONT = Font(name="Calibri", size=15, bold=True, color="1F4E78")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="1F4E78")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="000000")
BODY_FONT = Font(name="Calibri", size=10, color="000000")
MUTED_FONT = Font(name="Calibri", size=9, italic=True, color="595959")

THIN_SIDE = Side(border_style="thin", color="D9D9D9")
GRID_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

JOB_ROLE_BASE_SALARY: dict[str, int] = {
    "Technician": 3500,
    "Analyst": 4000,
    "Specialist": 4500,
    "Developer": 5000,
    "Consultant": 5500,
    "Engineer": 6000,
    "Manager": 6000,
}


def style_header_row(ws: openpyxl.worksheet.worksheet.Worksheet, row_idx: int, max_col: int) -> None:
    for c in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = GRID_BORDER
    ws.row_dimensions[row_idx].height = 24


def add_excel_table(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    name: str,
    ref: str,
    style_name: str = "TableStyleMedium2",
) -> None:
    tab = Table(displayName=name, ref=ref)
    tab.tableStyleInfo = TableStyleInfo(
        name=style_name,
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tab)


def autofit_columns(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    min_width: int = 12,
    max_width: int = 42,
    sample_rows: int = 200,
) -> None:
    for col_cells in ws.columns:
        col_idx = col_cells[0].column
        col_letter = get_column_letter(col_idx)
        max_len = min_width
        for cell in col_cells[:sample_rows]:
            val = cell.value
            if val is not None:
                text_val = str(val)
                if text_val.startswith("="):
                    continue
                max_len = max(max_len, min(len(text_val) + 3, max_width))
        ws.column_dimensions[col_letter].width = max_len


def build_workbook() -> Path:
    if not PROCESSED_CSV_PATH.exists():
        raise FileNotFoundError(f"Missing processed CSV: {PROCESSED_CSV_PATH}")

    df = pd.read_csv(PROCESSED_CSV_PATH)
    df["hire_date_dt"] = pd.to_datetime(df["hire_date"]).dt.date
    n_rows = len(df)
    data_end_row = n_rows + 1

    stat_data = json.loads(STAT_JSON_PATH.read_text(encoding="utf-8")) if STAT_JSON_PATH.exists() else {}
    seg_data = json.loads(SEG_JSON_PATH.read_text(encoding="utf-8")) if SEG_JSON_PATH.exists() else {}

    # Exact column letter map for 'Cleaned Employee Data'
    col_map = {col: get_column_letter(i) for i, col in enumerate(df.columns[:-1], start=1)}
    data_sheet = "'Cleaned Employee Data'"

    def col_rng(col_name: str) -> str:
        letter = col_map[col_name]
        return f"{data_sheet}!${letter}$2:${letter}${data_end_row}"

    wb = openpyxl.Workbook()
    # Rename default sheet to Executive Summary
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"

    ws_workforce = wb.create_sheet("Workforce Overview")
    ws_dept = wb.create_sheet("Department Analysis")
    ws_role = wb.create_sheet("Job Role Analysis")
    ws_comp = wb.create_sheet("Compensation Analysis")
    ws_tenure = wb.create_sheet("Tenure Analysis")
    ws_sat = wb.create_sheet("Satisfaction Analysis")
    ws_stat = wb.create_sheet("Statistical Summary")
    ws_data = wb.create_sheet("Cleaned Employee Data")

    # =========================================================================
    # 9. Cleaned Employee Data (100,000 rows x 24 columns as Excel Table)
    # =========================================================================
    export_cols = [c for c in df.columns if c != "hire_date_dt"]
    ws_data.append(export_cols)
    style_header_row(ws_data, 1, len(export_cols))

    df_export = df.copy()
    df_export["hire_date"] = df_export["hire_date_dt"]
    for row_tuple in df_export[export_cols].itertuples(index=False, name=None):
        ws_data.append(list(row_tuple))

    # Apply formats on column headers / sample formats across rows
    hire_col_idx = export_cols.index("hire_date") + 1
    sal_col_idx = export_cols.index("monthly_salary") + 1
    sat_col_idx = export_cols.index("employee_satisfaction_score") + 1
    for r in range(2, data_end_row + 1):
        ws_data.cell(row=r, column=hire_col_idx).number_format = "yyyy-mm-dd"
        ws_data.cell(row=r, column=sal_col_idx).number_format = "$#,##0"
        ws_data.cell(row=r, column=sat_col_idx).number_format = "0.00"

    ws_data.freeze_panes = "A2"
    last_data_col_letter = get_column_letter(len(export_cols))
    add_excel_table(ws_data, "tbl_CleanedEmployees", f"A1:{last_data_col_letter}{data_end_row}")
    autofit_columns(ws_data, min_width=13, max_width=26, sample_rows=50)

    # =========================================================================
    # 3. Department Analysis (9 departments with live formulas + chart)
    # =========================================================================
    ws_dept["A1"] = "Department Workforce, Compensation & Resignation Analysis"
    ws_dept["A1"].font = TITLE_FONT
    ws_dept["A2"] = "All metrics dynamically calculated via Excel COUNTIFS / SUMIFS / AVERAGEIFS referencing tbl_CleanedEmployees."
    ws_dept["A2"].font = MUTED_FONT

    dept_headers = [
        "Department",
        "Headcount",
        "Workforce Share %",
        "Active Count",
        "Resigned Count",
        "Resignation Share %",
        "Diff vs Baseline (pp)",
        "Total Monthly Payroll",
        "Mean Monthly Salary",
        "Mean Satisfaction",
        "Avg Weekly Hours",
    ]
    for c_idx, h in enumerate(dept_headers, start=1):
        ws_dept.cell(row=4, column=c_idx, value=h)
    style_header_row(ws_dept, 4, len(dept_headers))

    departments = sorted(df["department"].unique().tolist())
    for i, dept_name in enumerate(departments, start=5):
        ws_dept.cell(row=i, column=1, value=dept_name)
        ws_dept.cell(row=i, column=2, value=f'=COUNTIF({col_rng("department")}, A{i})').number_format = "#,##0"
        ws_dept.cell(row=i, column=3, value=f"=B{i}/$B$14").number_format = "0.00%"
        ws_dept.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("department")}, A{i}, {col_rng("resigned")}, FALSE)').number_format = "#,##0"
        ws_dept.cell(row=i, column=5, value=f'=COUNTIFS({col_rng("department")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_dept.cell(row=i, column=6, value=f"=E{i}/B{i}").number_format = "0.00%"
        ws_dept.cell(row=i, column=7, value=f"=(F{i}-$F$14)*100").number_format = "+0.00;-0.00;0.00"
        ws_dept.cell(row=i, column=8, value=f'=SUMIF({col_rng("department")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0"
        ws_dept.cell(row=i, column=9, value=f'=AVERAGEIF({col_rng("department")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        ws_dept.cell(row=i, column=10, value=f'=AVERAGEIF({col_rng("department")}, A{i}, {col_rng("employee_satisfaction_score")})').number_format = "0.000"
        ws_dept.cell(row=i, column=11, value=f'=AVERAGEIF({col_rng("department")}, A{i}, {col_rng("work_hours_per_week")})').number_format = "0.00"
        for c_idx in range(1, len(dept_headers) + 1):
            ws_dept.cell(row=i, column=c_idx).border = GRID_BORDER

    # Totals Row (row 14)
    ws_dept.cell(row=14, column=1, value="Total / Company Baseline")
    ws_dept.cell(row=14, column=2, value="=SUM(B5:B13)").number_format = "#,##0"
    ws_dept.cell(row=14, column=3, value="=SUM(C5:C13)").number_format = "0.00%"
    ws_dept.cell(row=14, column=4, value="=SUM(D5:D13)").number_format = "#,##0"
    ws_dept.cell(row=14, column=5, value="=SUM(E5:E13)").number_format = "#,##0"
    ws_dept.cell(row=14, column=6, value="=E14/B14").number_format = "0.00%"
    ws_dept.cell(row=14, column=7, value="0.00")
    ws_dept.cell(row=14, column=8, value="=SUM(H5:H13)").number_format = "$#,##0"
    ws_dept.cell(row=14, column=9, value=f'=AVERAGE({col_rng("monthly_salary")})').number_format = "$#,##0.00"
    ws_dept.cell(row=14, column=10, value=f'=AVERAGE({col_rng("employee_satisfaction_score")})').number_format = "0.000"
    ws_dept.cell(row=14, column=11, value=f'=AVERAGE({col_rng("work_hours_per_week")})').number_format = "0.00"
    for c_idx in range(1, len(dept_headers) + 1):
        c = ws_dept.cell(row=14, column=c_idx)
        c.font = BOLD_FONT
        c.fill = ACCENT_FILL
        c.border = GRID_BORDER

    add_excel_table(ws_dept, "tbl_DepartmentSummary", "A4:K13")

    chart_dept = BarChart()
    chart_dept.title = "Cross-Sectional Resignation Share (%) by Department"
    chart_dept.y_axis.title = "Resignation Share"
    chart_dept.y_axis.number_format = "0.0%"
    chart_dept.legend = None
    data_ref = Reference(ws_dept, min_col=6, min_row=4, max_row=13)
    cats_ref = Reference(ws_dept, min_col=1, min_row=5, max_row=13)
    chart_dept.add_data(data_ref, titles_from_data=True)
    chart_dept.set_categories(cats_ref)
    chart_dept.width = 18
    chart_dept.height = 10
    ws_dept.add_chart(chart_dept, "A17")
    autofit_columns(ws_dept, min_width=14, max_width=24)

    # =========================================================================
    # 4. Job Role Analysis (7 roles with base pay + dynamic formulas + chart)
    # =========================================================================
    ws_role["A1"] = "Job Role Headcount, Pay Band & Resignation Analysis"
    ws_role["A1"].font = TITLE_FONT
    ws_role["A2"] = "Note: Monthly Salary = Base Monthly Salary * (1 + 0.1 * Performance_Score) across 100% of records."
    ws_role["A2"].font = MUTED_FONT

    role_headers = [
        "Job Title",
        "Base Monthly Salary",
        "Headcount",
        "Workforce Share %",
        "Active Count",
        "Resigned Count",
        "Resignation Share %",
        "Mean Monthly Salary",
        "Avg Pay Multiplier",
        "Mean Satisfaction",
    ]
    for c_idx, h in enumerate(role_headers, start=1):
        ws_role.cell(row=4, column=c_idx, value=h)
    style_header_row(ws_role, 4, len(role_headers))

    roles = sorted(df["job_title"].unique().tolist())
    for i, role_name in enumerate(roles, start=5):
        ws_role.cell(row=i, column=1, value=role_name)
        ws_role.cell(row=i, column=2, value=JOB_ROLE_BASE_SALARY[role_name]).number_format = "$#,##0"
        ws_role.cell(row=i, column=3, value=f'=COUNTIF({col_rng("job_title")}, A{i})').number_format = "#,##0"
        ws_role.cell(row=i, column=4, value=f"=C{i}/$C$12").number_format = "0.00%"
        ws_role.cell(row=i, column=5, value=f'=COUNTIFS({col_rng("job_title")}, A{i}, {col_rng("resigned")}, FALSE)').number_format = "#,##0"
        ws_role.cell(row=i, column=6, value=f'=COUNTIFS({col_rng("job_title")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_role.cell(row=i, column=7, value=f"=F{i}/C{i}").number_format = "0.00%"
        ws_role.cell(row=i, column=8, value=f'=AVERAGEIF({col_rng("job_title")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        ws_role.cell(row=i, column=9, value=f"=H{i}/B{i}").number_format = "0.0000"
        ws_role.cell(row=i, column=10, value=f'=AVERAGEIF({col_rng("job_title")}, A{i}, {col_rng("employee_satisfaction_score")})').number_format = "0.000"
        for c_idx in range(1, len(role_headers) + 1):
            ws_role.cell(row=i, column=c_idx).border = GRID_BORDER

    ws_role.cell(row=12, column=1, value="Total / Company Baseline")
    ws_role.cell(row=12, column=2, value="=AVERAGE(B5:B11)").number_format = "$#,##0"
    ws_role.cell(row=12, column=3, value="=SUM(C5:C11)").number_format = "#,##0"
    ws_role.cell(row=12, column=4, value="=SUM(D5:D11)").number_format = "0.00%"
    ws_role.cell(row=12, column=5, value="=SUM(E5:E11)").number_format = "#,##0"
    ws_role.cell(row=12, column=6, value="=SUM(F5:F11)").number_format = "#,##0"
    ws_role.cell(row=12, column=7, value="=F12/C12").number_format = "0.00%"
    ws_role.cell(row=12, column=8, value=f'=AVERAGE({col_rng("monthly_salary")})').number_format = "$#,##0.00"
    ws_role.cell(row=12, column=9, value="=AVERAGE(I5:I11)").number_format = "0.0000"
    ws_role.cell(row=12, column=10, value=f'=AVERAGE({col_rng("employee_satisfaction_score")})').number_format = "0.000"
    for c_idx in range(1, len(role_headers) + 1):
        c = ws_role.cell(row=12, column=c_idx)
        c.font = BOLD_FONT
        c.fill = ACCENT_FILL
        c.border = GRID_BORDER

    add_excel_table(ws_role, "tbl_JobRoleSummary", "A4:J11")

    chart_role = BarChart()
    chart_role.title = "Base vs. Actual Mean Monthly Salary by Job Title"
    chart_role.y_axis.title = "Monthly Salary"
    data_ref_r = Reference(ws_role, min_col=2, max_col=2, min_row=4, max_row=11)
    data_ref_mean = Reference(ws_role, min_col=8, max_col=8, min_row=4, max_row=11)
    cats_ref_r = Reference(ws_role, min_col=1, min_row=5, max_row=11)
    chart_role.add_data(data_ref_r, titles_from_data=True)
    chart_role.add_data(data_ref_mean, titles_from_data=True)
    chart_role.set_categories(cats_ref_r)
    chart_role.width = 18
    chart_role.height = 10
    ws_role.add_chart(chart_role, "A15")
    autofit_columns(ws_role, min_width=14, max_width=24)

    # =========================================================================
    # 2. Workforce Overview (Gender, Education, Remote Work, Age Bands)
    # =========================================================================
    ws_workforce["A1"] = "Workforce Demographic & Remote-Work Overview"
    ws_workforce["A1"].font = TITLE_FONT

    # Table 1: Gender
    ws_workforce["A3"] = "1. Breakdown by Gender"
    ws_workforce["A3"].font = SECTION_FONT
    g_headers = ["Gender", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Salary"]
    for c_idx, h in enumerate(g_headers, start=1):
        ws_workforce.cell(row=4, column=c_idx, value=h)
    style_header_row(ws_workforce, 4, len(g_headers))

    for i, g in enumerate(["Female", "Male", "Other"], start=5):
        ws_workforce.cell(row=i, column=1, value=g)
        ws_workforce.cell(row=i, column=2, value=f'=COUNTIF({col_rng("gender")}, A{i})').number_format = "#,##0"
        ws_workforce.cell(row=i, column=3, value=f"=B{i}/SUM($B$5:$B$7)").number_format = "0.00%"
        ws_workforce.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("gender")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_workforce.cell(row=i, column=5, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws_workforce.cell(row=i, column=6, value=f'=AVERAGEIF({col_rng("gender")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        for c_idx in range(1, 7):
            ws_workforce.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_workforce, "tbl_GenderOverview", "A4:F7")

    # Table 2: Education Level
    ws_workforce["A10"] = "2. Breakdown by Education Level"
    ws_workforce["A10"].font = SECTION_FONT
    e_headers = ["Education Level", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Salary"]
    for c_idx, h in enumerate(e_headers, start=1):
        ws_workforce.cell(row=11, column=c_idx, value=h)
    style_header_row(ws_workforce, 11, len(e_headers))

    for i, edu in enumerate(["High School", "Bachelor", "Master", "PhD"], start=12):
        ws_workforce.cell(row=i, column=1, value=edu)
        ws_workforce.cell(row=i, column=2, value=f'=COUNTIF({col_rng("education_level")}, A{i})').number_format = "#,##0"
        ws_workforce.cell(row=i, column=3, value=f"=B{i}/SUM($B$12:$B$15)").number_format = "0.00%"
        ws_workforce.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("education_level")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_workforce.cell(row=i, column=5, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws_workforce.cell(row=i, column=6, value=f'=AVERAGEIF({col_rng("education_level")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        for c_idx in range(1, 7):
            ws_workforce.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_workforce, "tbl_EducationOverview", "A11:F15")

    # Table 3: Remote Work Frequency
    ws_workforce["A18"] = "3. Breakdown by Remote Work Frequency (%)"
    ws_workforce["A18"].font = SECTION_FONT
    r_headers = ["Remote %", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Satisfaction"]
    for c_idx, h in enumerate(r_headers, start=1):
        ws_workforce.cell(row=19, column=c_idx, value=h)
    style_header_row(ws_workforce, 19, len(r_headers))

    for i, rem in enumerate([0, 25, 50, 75, 100], start=20):
        ws_workforce.cell(row=i, column=1, value=rem).number_format = "0"
        ws_workforce.cell(row=i, column=2, value=f'=COUNTIF({col_rng("remote_work_frequency")}, A{i})').number_format = "#,##0"
        ws_workforce.cell(row=i, column=3, value=f"=B{i}/SUM($B$20:$B$24)").number_format = "0.00%"
        ws_workforce.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("remote_work_frequency")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_workforce.cell(row=i, column=5, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws_workforce.cell(row=i, column=6, value=f'=AVERAGEIF({col_rng("remote_work_frequency")}, A{i}, {col_rng("employee_satisfaction_score")})').number_format = "0.000"
        for c_idx in range(1, 7):
            ws_workforce.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_workforce, "tbl_RemoteOverview", "A19:F24")
    autofit_columns(ws_workforce, min_width=15, max_width=24)

    # =========================================================================
    # 5. Compensation Analysis (Bands, Stayed vs Resigned, XLOOKUP Role Matrix)
    # =========================================================================
    ws_comp["A1"] = "Compensation Structure, Bands & Pay Matrix Analysis"
    ws_comp["A1"].font = TITLE_FONT

    ws_comp["A3"] = "1. Compensation Band Summary (Dynamic COUNTIFS / AVERAGEIFS)"
    ws_comp["A3"].font = SECTION_FONT
    cb_headers = ["Compensation Band", "Min Salary", "Max Salary", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Salary"]
    for c_idx, h in enumerate(cb_headers, start=1):
        ws_comp.cell(row=4, column=c_idx, value=h)
    style_header_row(ws_comp, 4, len(cb_headers))

    comp_bands = [
        ("Lower (<5,000)", 0, 4999),
        ("Lower-Mid (5,000-6,499)", 5000, 6499),
        ("Upper-Mid (6,500-7,799)", 6500, 7799),
        ("High (>=7,800)", 7800, 999999),
    ]
    for i, (label, lo, hi) in enumerate(comp_bands, start=5):
        ws_comp.cell(row=i, column=1, value=label)
        ws_comp.cell(row=i, column=2, value=lo).number_format = "$#,##0"
        ws_comp.cell(row=i, column=3, value=hi).number_format = "$#,##0"
        ws_comp.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("monthly_salary")}, ">="&B{i}, {col_rng("monthly_salary")}, "<="&C{i})').number_format = "#,##0"
        ws_comp.cell(row=i, column=5, value=f"=D{i}/SUM($D$5:$D$8)").number_format = "0.00%"
        ws_comp.cell(row=i, column=6, value=f'=COUNTIFS({col_rng("monthly_salary")}, ">="&B{i}, {col_rng("monthly_salary")}, "<="&C{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_comp.cell(row=i, column=7, value=f"=F{i}/D{i}").number_format = "0.00%"
        ws_comp.cell(row=i, column=8, value=f'=AVERAGEIFS({col_rng("monthly_salary")}, {col_rng("monthly_salary")}, ">="&B{i}, {col_rng("monthly_salary")}, "<="&C{i})').number_format = "$#,##0.00"
        for c_idx in range(1, 9):
            ws_comp.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_comp, "tbl_CompensationBands", "A4:H8")

    # Active vs Resigned Salary Comparison
    ws_comp["A11"] = "2. Stayed vs. Resigned Salary Comparison"
    ws_comp["A11"].font = SECTION_FONT
    sr_headers = ["Employment Status", "Headcount", "Mean Salary", "Min Salary", "Max Salary"]
    for c_idx, h in enumerate(sr_headers, start=1):
        ws_comp.cell(row=12, column=c_idx, value=h)
    style_header_row(ws_comp, 12, len(sr_headers))
    for i, (lbl, flag) in enumerate([("Active", "FALSE"), ("Resigned", "TRUE")], start=13):
        ws_comp.cell(row=i, column=1, value=lbl)
        ws_comp.cell(row=i, column=2, value=f'=COUNTIF({col_rng("resigned")}, {flag})').number_format = "#,##0"
        ws_comp.cell(row=i, column=3, value=f'=AVERAGEIF({col_rng("resigned")}, {flag}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        ws_comp.cell(row=i, column=4, value=f'=_xlfn.MINIFS({col_rng("monthly_salary")}, {col_rng("resigned")}, {flag})').number_format = "$#,##0"
        ws_comp.cell(row=i, column=5, value=f'=_xlfn.MAXIFS({col_rng("monthly_salary")}, {col_rng("resigned")}, {flag})').number_format = "$#,##0"
        for c_idx in range(1, 6):
            ws_comp.cell(row=i, column=c_idx).border = GRID_BORDER

    # Role x Performance Pay Matrix using XLOOKUP
    ws_comp["A17"] = "3. Deterministic Role x Performance Salary Schedule (Computed via _xlfn.XLOOKUP)"
    ws_comp["A17"].font = SECTION_FONT
    mat_headers = ["Job Title", "Base Salary (XLOOKUP)", "Score 1 (+10%)", "Score 2 (+20%)", "Score 3 (+30%)", "Score 4 (+40%)", "Score 5 (+50%)"]
    for c_idx, h in enumerate(mat_headers, start=1):
        ws_comp.cell(row=18, column=c_idx, value=h)
    style_header_row(ws_comp, 18, len(mat_headers))

    for i, role_name in enumerate(roles, start=19):
        ws_comp.cell(row=i, column=1, value=role_name)
        ws_comp.cell(
            row=i,
            column=2,
            value=f"=_xlfn.XLOOKUP(A{i}, 'Job Role Analysis'!$A$5:$A$11, 'Job Role Analysis'!$B$5:$B$11, 0)",
        ).number_format = "$#,##0"
        for score in range(1, 6):
            c = ws_comp.cell(row=i, column=2 + score, value=f"=$B{i}*(1+0.1*{score})")
            c.number_format = "$#,##0"
        for c_idx in range(1, 8):
            ws_comp.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_comp, "tbl_PaySchedule", "A18:G25")
    autofit_columns(ws_comp, min_width=15, max_width=28)

    # =========================================================================
    # 6. Tenure Analysis (Exact Years + Tenure Bands + Hire Cohorts)
    # =========================================================================
    ws_tenure["A1"] = "Tenure, Career & Hiring Cohort Analysis"
    ws_tenure["A1"].font = TITLE_FONT
    ws_tenure["A2"] = "Limitation: years_at_company accrues to 2024-09-04 even for resigned staff; year 10 (n=44) is a single-day boundary artifact."
    ws_tenure["A2"].font = MUTED_FONT

    ws_tenure["A4"] = "1. Exact Years at Company (0-10)"
    ws_tenure["A4"].font = SECTION_FONT
    ty_headers = ["Years at Company", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Salary"]
    for c_idx, h in enumerate(ty_headers, start=1):
        ws_tenure.cell(row=5, column=c_idx, value=h)
    style_header_row(ws_tenure, 5, len(ty_headers))

    for i, yr in enumerate(range(0, 11), start=6):
        ws_tenure.cell(row=i, column=1, value=yr)
        ws_tenure.cell(row=i, column=2, value=f'=COUNTIF({col_rng("years_at_company")}, A{i})').number_format = "#,##0"
        ws_tenure.cell(row=i, column=3, value=f"=B{i}/SUM($B$6:$B$16)").number_format = "0.00%"
        ws_tenure.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("years_at_company")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_tenure.cell(row=i, column=5, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws_tenure.cell(row=i, column=6, value=f'=AVERAGEIF({col_rng("years_at_company")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        for c_idx in range(1, 7):
            ws_tenure.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_tenure, "tbl_TenureYears", "A5:F16")

    ws_tenure["A19"] = "2. Hire Year Cohorts (2014-2024)"
    ws_tenure["A19"].font = SECTION_FONT
    ch_headers = ["Hire Year", "Cohort Headcount", "Share %", "Resigned Count", "Cumulative Resignation Share %", "Implausible Hire Age Count"]
    for c_idx, h in enumerate(ch_headers, start=1):
        ws_tenure.cell(row=20, column=c_idx, value=h)
    style_header_row(ws_tenure, 20, len(ch_headers))

    for i, hy in enumerate(range(2014, 2025), start=21):
        ws_tenure.cell(row=i, column=1, value=hy)
        ws_tenure.cell(row=i, column=2, value=f'=COUNTIF({col_rng("hire_year")}, A{i})').number_format = "#,##0"
        ws_tenure.cell(row=i, column=3, value=f"=B{i}/SUM($B$21:$B$31)").number_format = "0.00%"
        ws_tenure.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("hire_year")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_tenure.cell(row=i, column=5, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws_tenure.cell(row=i, column=6, value=f'=COUNTIFS({col_rng("hire_year")}, A{i}, {col_rng("flag_implausible_hire_age")}, TRUE)').number_format = "#,##0"
        for c_idx in range(1, 7):
            ws_tenure.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_tenure, "tbl_HireCohorts", "A20:F31")
    autofit_columns(ws_tenure, min_width=15, max_width=28)

    # =========================================================================
    # 7. Satisfaction Analysis (Satisfaction Bands + Performance Distribution)
    # =========================================================================
    ws_sat["A1"] = "Employee Satisfaction & Performance Distribution Analysis"
    ws_sat["A1"].font = TITLE_FONT

    ws_sat["A3"] = "1. Satisfaction Bands (1.00 - 5.00)"
    ws_sat["A3"].font = SECTION_FONT
    sb_headers = ["Satisfaction Band", "Min Score", "Max Score", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Score"]
    for c_idx, h in enumerate(sb_headers, start=1):
        ws_sat.cell(row=4, column=c_idx, value=h)
    style_header_row(ws_sat, 4, len(sb_headers))

    sat_bands = [
        ("1.00-1.99 (Low)", 1.00, 1.9999),
        ("2.00-2.99 (Below Avg)", 2.00, 2.9999),
        ("3.00-3.99 (Above Avg)", 3.00, 3.9999),
        ("4.00-5.00 (High)", 4.00, 5.0001),
    ]
    for i, (lbl, lo, hi) in enumerate(sat_bands, start=5):
        ws_sat.cell(row=i, column=1, value=lbl)
        ws_sat.cell(row=i, column=2, value=lo).number_format = "0.00"
        ws_sat.cell(row=i, column=3, value=round(hi, 2)).number_format = "0.00"
        ws_sat.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("employee_satisfaction_score")}, ">="&B{i}, {col_rng("employee_satisfaction_score")}, "<="&{hi})').number_format = "#,##0"
        ws_sat.cell(row=i, column=5, value=f"=D{i}/SUM($D$5:$D$8)").number_format = "0.00%"
        ws_sat.cell(row=i, column=6, value=f'=COUNTIFS({col_rng("employee_satisfaction_score")}, ">="&B{i}, {col_rng("employee_satisfaction_score")}, "<="&{hi}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_sat.cell(row=i, column=7, value=f"=F{i}/D{i}").number_format = "0.00%"
        ws_sat.cell(row=i, column=8, value=f'=AVERAGEIFS({col_rng("employee_satisfaction_score")}, {col_rng("employee_satisfaction_score")}, ">="&B{i}, {col_rng("employee_satisfaction_score")}, "<="&{hi})').number_format = "0.000"
        for c_idx in range(1, 9):
            ws_sat.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_sat, "tbl_SatisfactionBands", "A4:H8")

    ws_sat["A11"] = "2. Performance Score Distribution (1-5)"
    ws_sat["A11"].font = SECTION_FONT
    pf_headers = ["Performance Score", "Headcount", "Share %", "Resigned", "Resignation Share %", "Mean Salary", "Mean Satisfaction"]
    for c_idx, h in enumerate(pf_headers, start=1):
        ws_sat.cell(row=12, column=c_idx, value=h)
    style_header_row(ws_sat, 12, len(pf_headers))

    for i, sc in enumerate(range(1, 6), start=13):
        ws_sat.cell(row=i, column=1, value=sc)
        ws_sat.cell(row=i, column=2, value=f'=COUNTIF({col_rng("performance_score")}, A{i})').number_format = "#,##0"
        ws_sat.cell(row=i, column=3, value=f"=B{i}/SUM($B$13:$B$17)").number_format = "0.00%"
        ws_sat.cell(row=i, column=4, value=f'=COUNTIFS({col_rng("performance_score")}, A{i}, {col_rng("resigned")}, TRUE)').number_format = "#,##0"
        ws_sat.cell(row=i, column=5, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws_sat.cell(row=i, column=6, value=f'=AVERAGEIF({col_rng("performance_score")}, A{i}, {col_rng("monthly_salary")})').number_format = "$#,##0.00"
        ws_sat.cell(row=i, column=7, value=f'=AVERAGEIF({col_rng("performance_score")}, A{i}, {col_rng("employee_satisfaction_score")})').number_format = "0.000"
        for c_idx in range(1, 8):
            ws_sat.cell(row=i, column=c_idx).border = GRID_BORDER
    add_excel_table(ws_sat, "tbl_PerformanceScores", "A12:G17")
    autofit_columns(ws_sat, min_width=15, max_width=26)

    # =========================================================================
    # 8. Statistical Summary (SciPy + Statsmodels outputs + XLOOKUP inspector)
    # =========================================================================
    ws_stat["A1"] = "Inferential Statistical Testing & Multiple-Testing Summary"
    ws_stat["A1"].font = TITLE_FONT
    ws_stat["A2"] = "Source: notebooks/03_statistical_analysis.ipynb (SciPy & Statsmodels). Zero features pass Benjamini-Hochberg FDR < 0.05."
    ws_stat["A2"].font = MUTED_FONT

    mt_rows = stat_data.get("multiple_testing", [])
    ws_stat["A4"] = "1. Combined Hypothesis Testing Ledger (22 Tests with Benjamini-Hochberg FDR & Bonferroni)"
    ws_stat["A4"].font = SECTION_FONT
    st_headers = ["Feature", "Test Family", "Statistic", "Raw p-Value", "FDR Adj p-Value", "Bonferroni p-Value", "Effect Size Name", "Effect Size", "Significant (FDR<0.05)?"]
    for c_idx, h in enumerate(st_headers, start=1):
        ws_stat.cell(row=5, column=c_idx, value=h)
    style_header_row(ws_stat, 5, len(st_headers))

    for idx, item in enumerate(mt_rows, start=6):
        ws_stat.cell(row=idx, column=1, value=item["feature"])
        ws_stat.cell(row=idx, column=2, value=item["test_family"])
        ws_stat.cell(row=idx, column=3, value=round(float(item["statistic"]), 4)).number_format = "0.0000"
        ws_stat.cell(row=idx, column=4, value=round(float(item["raw_p_value"]), 4)).number_format = "0.0000"
        ws_stat.cell(row=idx, column=5, value=round(float(item["p_adj_fdr_bh"]), 4)).number_format = "0.0000"
        ws_stat.cell(row=idx, column=6, value=round(float(item["p_adj_bonferroni"]), 4)).number_format = "0.0000"
        ws_stat.cell(row=idx, column=7, value=item["effect_size_name"])
        ws_stat.cell(row=idx, column=8, value=round(float(item["effect_size"]), 5)).number_format = "0.00000"
        ws_stat.cell(row=idx, column=9, value=f'=IF(E{idx}<0.05, "Yes", "No")')
        for c_idx in range(1, 10):
            ws_stat.cell(row=idx, column=c_idx).border = GRID_BORDER

    end_mt_row = 5 + len(mt_rows)
    if mt_rows:
        add_excel_table(ws_stat, "tbl_HypothesisTests", f"A5:I{end_mt_row}")

    # XLOOKUP Test Inspector on Statistical Summary
    insp_row = end_mt_row + 3
    ws_stat.cell(row=insp_row, column=1, value="2. Interactive Hypothesis Inspector (_xlfn.XLOOKUP)").font = SECTION_FONT
    ws_stat.cell(row=insp_row + 1, column=1, value="Lookup Feature:").font = BOLD_FONT
    ws_stat.cell(row=insp_row + 1, column=2, value="remote_work_frequency").fill = NOTE_FILL
    ws_stat.cell(row=insp_row + 2, column=1, value="Raw p-Value:").font = BOLD_FONT
    ws_stat.cell(row=insp_row + 2, column=2, value=f"=_xlfn.XLOOKUP(B{insp_row+1}, $A$6:$A${end_mt_row}, $D$6:$D${end_mt_row}, \"Not Found\")").number_format = "0.0000"
    ws_stat.cell(row=insp_row + 3, column=1, value="FDR Adjusted p-Value:").font = BOLD_FONT
    ws_stat.cell(row=insp_row + 3, column=2, value=f"=_xlfn.XLOOKUP(B{insp_row+1}, $A$6:$A${end_mt_row}, $E$6:$E${end_mt_row}, \"Not Found\")").number_format = "0.0000"
    ws_stat.cell(row=insp_row + 4, column=1, value="Decision:").font = BOLD_FONT
    ws_stat.cell(row=insp_row + 4, column=2, value=f'=IF(B{insp_row+3}<0.05, "Statistically Significant", "Not Significant (Null Retained)")')
    autofit_columns(ws_stat, min_width=16, max_width=32)

    # =========================================================================
    # 1. Executive Summary (Dynamic KPIs + XLOOKUP Panel + PivotTable Guide)
    # =========================================================================
    ws_exec["A1"] = "HR Workforce Analytics & Employee Retention Intelligence — Executive Summary"
    ws_exec["A1"].font = TITLE_FONT
    ws_exec["A2"] = "Snapshot Reference: 2024-09-04 | N = 100,000 Records | All KPIs formula-linked to Cleaned Employee Data."
    ws_exec["A2"].font = MUTED_FONT

    ws_exec["A4"] = "1. Key Workforce KPIs"
    ws_exec["A4"].font = SECTION_FONT
    kpi_headers = ["KPI Name", "Formula Value", "KPI Definition & Analytical Caveat"]
    for c_idx, h in enumerate(kpi_headers, start=1):
        ws_exec.cell(row=5, column=c_idx, value=h)
    style_header_row(ws_exec, 5, 3)

    kpis = [
        ("Total Employees", f'=COUNTA({col_rng("employee_id")})', "#,##0", "Total unique employee records in cross-sectional snapshot."),
        ("Active Employees", f'=COUNTIF({col_rng("resigned")}, FALSE)', "#,##0", "Employees with resigned = FALSE."),
        ("Resigned Employees", f'=COUNTIF({col_rng("resigned")}, TRUE)', "#,##0", "Employees with resigned = TRUE."),
        ("Overall Resignation Share", "=B8/B6", "0.00%", "Cross-sectional resigned share (NOT an annual attrition rate; no exit dates exist)."),
        ("Total Monthly Payroll", f'=SUM({col_rng("monthly_salary")})', "$#,##0", "Sum of monthly_salary across all records (currency unit unspecified in source)."),
        ("Mean Monthly Salary", f'=AVERAGE({col_rng("monthly_salary")})', "$#,##0.00", "100% determined by Base(Job_Title) * (1 + 0.1 * Performance_Score)."),
        ("Median Monthly Salary", f'=MEDIAN({col_rng("monthly_salary")})', "$#,##0.00", "Exact 50th percentile monthly_salary."),
        ("Mean Satisfaction Score", f'=AVERAGE({col_rng("employee_satisfaction_score")})', "0.000", "Scale 1.00-5.00; uncorrelated with resignation (FDR p > 0.05)."),
        ("Implausible Hire Age Flags", f'=COUNTIF({col_rng("flag_implausible_hire_age")}, TRUE)', "#,##0", "Synthetic records with implied hire age < 18 (retained & flagged)."),
        ("Zero-Tenure Promotion Flags", f'=COUNTIF({col_rng("flag_promo_at_zero_tenure")}, TRUE)', "#,##0", "Synthetic records with years_at_company = 0 and promotions > 0."),
    ]
    for offset, (name, formula, num_fmt, note) in enumerate(kpis, start=6):
        ws_exec.cell(row=offset, column=1, value=name).font = BOLD_FONT
        val_cell = ws_exec.cell(row=offset, column=2, value=formula)
        val_cell.number_format = num_fmt
        val_cell.font = BOLD_FONT
        val_cell.fill = CARD_FILL
        ws_exec.cell(row=offset, column=3, value=note).font = BODY_FONT
        for c_idx in range(1, 4):
            ws_exec.cell(row=offset, column=c_idx).border = GRID_BORDER

    # Interactive XLOOKUP Quick Lookup Panel
    ws_exec["A18"] = "2. Interactive Department & Role Quick Lookup (_xlfn.XLOOKUP)"
    ws_exec["A18"].font = SECTION_FONT
    ws_exec["A19"] = "Selected Department (edit cell B19):"
    ws_exec["A19"].font = BOLD_FONT
    ws_exec["B19"] = "Finance"
    ws_exec["B19"].fill = NOTE_FILL
    ws_exec["A20"] = "Dept Headcount:"
    ws_exec["B20"] = "=_xlfn.XLOOKUP(B19, 'Department Analysis'!$A$5:$A$13, 'Department Analysis'!$B$5:$B$13, \"Not Found\")"
    ws_exec["B20"].number_format = "#,##0"
    ws_exec["A21"] = "Dept Resignation Share:"
    ws_exec["B21"] = "=_xlfn.XLOOKUP(B19, 'Department Analysis'!$A$5:$A$13, 'Department Analysis'!$F$5:$F$13, 0)"
    ws_exec["B21"].number_format = "0.00%"
    ws_exec["A22"] = "Dept Mean Salary:"
    ws_exec["B22"] = "=_xlfn.XLOOKUP(B19, 'Department Analysis'!$A$5:$A$13, 'Department Analysis'!$I$5:$I$13, 0)"
    ws_exec["B22"].number_format = "$#,##0.00"

    ws_exec["A24"] = "Selected Job Title (edit cell B24):"
    ws_exec["A24"].font = BOLD_FONT
    ws_exec["B24"] = "Engineer"
    ws_exec["B24"].fill = NOTE_FILL
    ws_exec["A25"] = "Base Monthly Salary:"
    ws_exec["B25"] = "=_xlfn.XLOOKUP(B24, 'Job Role Analysis'!$A$5:$A$11, 'Job Role Analysis'!$B$5:$B$11, 0)"
    ws_exec["B25"].number_format = "$#,##0"
    ws_exec["A26"] = "Role Resignation Share:"
    ws_exec["B26"] = "=_xlfn.XLOOKUP(B24, 'Job Role Analysis'!$A$5:$A$11, 'Job Role Analysis'!$G$5:$G$11, 0)"
    ws_exec["B26"].number_format = "0.00%"

    # PivotTable & Power Query Instructions
    ws_exec["A29"] = "3. PivotTable & Power Query Setup Instructions (Important Disclosure)"
    ws_exec["A29"].font = SECTION_FONT
    instructions = [
        "OpenPyXL generates structured Excel Tables (tbl_CleanedEmployees on 'Cleaned Employee Data') rather than binary PivotCache XML.",
        "To insert a live PivotTable: Select any cell in 'Cleaned Employee Data'!A1:X100001 -> Insert -> PivotTable -> From Table/Range ('tbl_CleanedEmployees').",
        "Recommended Pivot: Rows = department, Columns = job_title, Values = Count of employee_id & Average of monthly_salary, Filters = flag_implausible_hire_age.",
        "For Power Query refresh from CSV: Data -> Get Data -> From File -> From Text/CSV -> select data/processed/employee_workforce_cleaned.csv -> Load To Table.",
    ]
    for idx, line in enumerate(instructions, start=30):
        ws_exec.cell(row=idx, column=1, value=f"{idx - 29}. {line}").font = BODY_FONT

    ws_exec.column_dimensions["A"].width = 34
    ws_exec.column_dimensions["B"].width = 22
    ws_exec.column_dimensions["C"].width = 76

    OUT_XLSX_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_XLSX_PATH)
    return OUT_XLSX_PATH


def main() -> None:
    out_path = build_workbook()
    print(f"Saved Excel workbook to {out_path} ({out_path.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
