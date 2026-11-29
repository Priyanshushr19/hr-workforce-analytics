"""Phase 3 QA tests: notebooks, JSON reports, Excel workbook, and KPI reconciliation."""

from __future__ import annotations

import json
from pathlib import Path

import nbformat
import openpyxl
import pandas as pd

from src.clean_data import RAW_CSV_PATH, sha256_file


def test_phase3_notebooks_exist_and_have_executed_outputs() -> None:
    nb_paths = [
        Path("notebooks/01_exploratory_data_analysis.ipynb"),
        Path("notebooks/02_employee_segmentation.ipynb"),
        Path("notebooks/03_statistical_analysis.ipynb"),
    ]
    for path in nb_paths:
        assert path.exists(), f"Missing notebook: {path}"
        nb = nbformat.read(path, as_version=4)
        code_cells = [c for c in nb.cells if c.cell_type == "code"]
        assert len(code_cells) >= 3
        for cell in code_cells:
            assert cell.execution_count is not None, f"Unexecuted cell in {path}"
            for out in cell.get("outputs", []):
                assert out.get("output_type") != "error", f"Cell error in {path}: {out}"


def test_phase3_reports_and_kpi_parity_with_phase2() -> None:
    eda = json.loads(Path("reports/eda_summary.json").read_text(encoding="utf-8"))
    stat = json.loads(Path("reports/statistical_summary.json").read_text(encoding="utf-8"))
    seg = json.loads(Path("reports/segmentation_summary.json").read_text(encoding="utf-8"))
    recon = json.loads(Path("reports/sql_reconciliation_summary.json").read_text(encoding="utf-8"))

    assert eda["total_employees"] == recon["sql_overall"]["total_employees"] == 100_000
    assert eda["resigned_employees"] == recon["sql_overall"]["resigned_employees"] == 10_010
    assert eda["overall_resignation_share_pct"] == recon["sql_overall"]["overall_resignation_share_pct"] == 10.01
    assert eda["mean_salary"] == recon["sql_overall"]["avg_monthly_salary"] == 6403.21
    assert eda["median_salary"] == recon["sql_overall"]["median_monthly_salary"] == 6500.0

    # Statistical audit checks: zero FDR-significant predictors
    fdr_sig = [r for r in stat["multiple_testing"] if r["significant_fdr_05"]]
    assert len(fdr_sig) == 0
    assert stat["logit_audit"]["llr_pvalue"] > 0.05

    # Segmentation headcount sums equal 100,000
    for seg_name, rows in seg.items():
        assert sum(r["headcount"] for r in rows) == 100_000, f"Segment {seg_name} sum != 100k"

    for md_report in [
        Path("reports/eda_report.md"),
        Path("reports/employee_segmentation_report.md"),
        Path("reports/statistical_analysis_report.md"),
    ]:
        assert md_report.exists() and md_report.stat().st_size > 500


def test_excel_workbook_structure_tables_and_formulas() -> None:
    xlsx_path = Path("excel/HR_Workforce_Analytics.xlsx")
    assert xlsx_path.exists(), "Excel workbook missing."
    wb = openpyxl.load_workbook(xlsx_path, read_only=False, data_only=False)

    expected_sheets = [
        "Executive Summary",
        "Workforce Overview",
        "Department Analysis",
        "Job Role Analysis",
        "Compensation Analysis",
        "Tenure Analysis",
        "Satisfaction Analysis",
        "Statistical Summary",
        "Cleaned Employee Data",
    ]
    assert wb.sheetnames == expected_sheets

    ws_data = wb["Cleaned Employee Data"]
    assert ws_data.max_row == 100_001
    assert ws_data.max_column == 24
    assert "tbl_CleanedEmployees" in ws_data.tables

    ws_exec = wb["Executive Summary"]
    assert str(ws_exec["B6"].value).startswith("=COUNTA(")
    assert "_xlfn.XLOOKUP" in str(ws_exec["B20"].value)

    ws_comp = wb["Compensation Analysis"]
    assert "_xlfn.XLOOKUP" in str(ws_comp["B19"].value)
    assert "_xlfn.MINIFS" in str(ws_comp["D13"].value)

    ws_stat = wb["Statistical Summary"]
    assert "tbl_HypothesisTests" in ws_stat.tables
    wb.close()


def test_raw_csv_still_untouched() -> None:
    log_data = json.loads(Path("reports/transformation_log.json").read_text(encoding="utf-8"))
    assert sha256_file(RAW_CSV_PATH) == log_data["raw_sha256_verified"]
