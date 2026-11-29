"""Automated integrity tests for Phase 1 cleaning and validation pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.clean_data import PROCESSED_CSV_PATH, RAW_CSV_PATH, clean_workforce_data, sha256_file
from src.validate_data import validate_outputs


def test_raw_file_unchanged_and_processed_exists() -> None:
    assert RAW_CSV_PATH.exists(), "Raw CSV must exist."
    assert PROCESSED_CSV_PATH.exists(), "Processed CSV must exist."
    log_data = json.loads(Path("reports/transformation_log.json").read_text(encoding="utf-8"))
    assert sha256_file(RAW_CSV_PATH) == log_data["raw_sha256_verified"]


def test_cleaned_schema_and_record_preservation() -> None:
    df_raw = pd.read_csv(RAW_CSV_PATH)
    df_clean = pd.read_csv(PROCESSED_CSV_PATH)

    assert len(df_clean) == len(df_raw) == 100_000
    assert df_clean.shape[1] == 24
    assert df_clean["employee_id"].is_unique
    assert int(df_clean.isna().sum().sum()) == 0
    assert int(df_clean["resigned"].sum()) == int(df_raw["Resigned"].sum()) == 10_010
    assert int(df_clean["monthly_salary"].sum()) == int(df_raw["Monthly_Salary"].sum())
    assert df_clean["hire_date"].str.match(r"^\d{4}-\d{2}-\d{2}$").all()
    assert int(df_clean["flag_implausible_hire_age"].sum()) == 3_784
    assert int(df_clean["flag_promo_at_zero_tenure"].sum()) == 6_764


def test_validation_checks_pass() -> None:
    summary = validate_outputs()
    assert all(summary["integrity_checks"].values())
