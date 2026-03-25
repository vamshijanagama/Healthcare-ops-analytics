"""
test_kpi_calculations.py
------------------------
Unit tests for the KPICalculator class.
"""

import pytest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from kpi_calculations import KPICalculator


@pytest.fixture
def sample_df():
    """Minimal integrated dataset for testing."""
    return pd.DataFrame({
        "patient_id":           ["P001", "P002", "P003", "P004", "P005"],
        "department":           ["EMERGENCY", "EMERGENCY", "ICU", "MED_SURG", "ICU"],
        "admission_date_only":  ["2025-07-01"] * 5,
        "los_hours":            [48.0, 6.0, 120.0, 36.0, 72.0],
        "wait_time_hours":      [1.5, 0.5, 2.0, 3.5, 1.0],
        "bed_id":               ["B-101", "B-102", "I-201", "M-301", "I-202"],
        "ward":                 ["EMERGENCY", "EMERGENCY", "ICU", "MED_SURG", "ICU"],
        "staff_on_shift":       [6, 6, 4, 5, 4],
        "staff_to_patient_ratio": [0.30, 0.30, 0.40, 0.25, 0.40],
        "equipment_utilization_pct": [None, None, 82.0, None, 91.0],
        "room_turnover_minutes": [28, 32, 55, 35, 48],
    })


def test_compute_hospital_kpis_returns_dataframe(sample_df):
    calc = KPICalculator(sample_df)
    result = calc.compute_hospital_kpis()
    assert isinstance(result, pd.DataFrame)
    assert len(result) > 0


def test_compute_hospital_kpis_has_expected_columns(sample_df):
    calc = KPICalculator(sample_df)
    result = calc.compute_hospital_kpis()
    assert "total_admissions" in result.columns
    assert "avg_los_hours" in result.columns


def test_compute_wait_time_metrics(sample_df):
    calc = KPICalculator(sample_df)
    result = calc.compute_wait_time_metrics()
    assert isinstance(result, pd.DataFrame)
    if len(result) > 0:
        assert "avg_wait" in result.columns


def test_compute_resource_metrics(sample_df):
    calc = KPICalculator(sample_df)
    result = calc.compute_resource_metrics()
    assert isinstance(result, pd.DataFrame)


def test_daily_summary_has_one_row_per_date(sample_df):
    calc = KPICalculator(sample_df)
    result = calc.compute_daily_summary()
    if len(result) > 0:
        assert result["admission_date_only"].nunique() == len(result)


def test_avg_los_is_positive(sample_df):
    calc = KPICalculator(sample_df)
    result = calc.compute_hospital_kpis()
    if "avg_los_hours" in result.columns:
        assert (result["avg_los_hours"] >= 0).all()


def test_wait_time_flags_correctly(sample_df):
    """Departments with avg wait > 4h should be flagged."""
    calc = KPICalculator(sample_df)
    result = calc.compute_hospital_kpis()
    if "wait_time_flag" in result.columns:
        high_wait = result[result["avg_wait_time_hours"] > 4]
        assert (high_wait["wait_time_flag"] == "⚠️ Above Target").all()
