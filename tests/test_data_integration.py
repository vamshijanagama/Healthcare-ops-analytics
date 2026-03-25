"""
test_data_integration.py
------------------------
Unit tests for the DataIntegrator class.
"""

import pytest
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from data_integration import DataIntegrator


@pytest.fixture
def sample_ehr():
    return pd.DataFrame({
        "patient_id":         ["P001", "P002", "P003"],
        "admission_date":     ["2025-07-01 08:00", "2025-07-01 10:00", "2025-07-02 14:00"],
        "discharge_date":     ["2025-07-03 09:00", None, "2025-07-04 11:00"],
        "department":         ["Emergency", "ICU", "Med/Surg"],
        "bed_id":             ["B-101", "I-201", "M-305"],
        "first_event_time":   ["2025-07-01 08:30", "2025-07-01 10:20", "2025-07-02 14:45"],
    })


@pytest.fixture
def sample_facility():
    return pd.DataFrame({
        "bed_id":                    ["B-101", "I-201", "M-305"],
        "ward":                      ["ED", "ICU", "Medical Surgical"],
        "room_turnover_minutes":     [28, 55, 35],
        "equipment_utilization_pct": [None, 82.0, None],
    })


@pytest.fixture
def sample_staff():
    return pd.DataFrame({
        "employee_id": ["E001", "E002", "E003"],
        "department":  ["EMERGENCY", "ICU", "MED_SURG"],
        "shift_start": ["2025-07-01 07:00", "2025-07-01 07:00", "2025-07-02 07:00"],
        "shift_end":   ["2025-07-01 19:00", "2025-07-01 19:00", "2025-07-02 19:00"],
    })


def test_merge_all_returns_dataframe(sample_ehr, sample_facility, sample_staff):
    integrator = DataIntegrator()
    result = integrator.merge_all(sample_ehr, sample_facility, sample_staff)
    assert isinstance(result, pd.DataFrame)
    assert len(result) > 0


def test_ehr_normalization_computes_los(sample_ehr, sample_facility, sample_staff):
    integrator = DataIntegrator()
    result = integrator.merge_all(sample_ehr, sample_facility, sample_staff)
    assert "los_hours" in result.columns
    # Patients with both dates should have positive LOS
    valid = result[result["los_hours"].notna()]
    assert (valid["los_hours"] >= 0).all()


def test_department_normalized_to_uppercase(sample_ehr, sample_facility, sample_staff):
    integrator = DataIntegrator()
    result = integrator.merge_all(sample_ehr, sample_facility, sample_staff)
    assert result["department"].str.isupper().all()


def test_admission_date_only_column_exists(sample_ehr, sample_facility, sample_staff):
    integrator = DataIntegrator()
    result = integrator.merge_all(sample_ehr, sample_facility, sample_staff)
    assert "admission_date_only" in result.columns


def test_no_duplicate_patients(sample_ehr, sample_facility, sample_staff):
    integrator = DataIntegrator()
    result = integrator.merge_all(sample_ehr, sample_facility, sample_staff)
    assert result["patient_id"].nunique() == len(sample_ehr)


def test_ward_mapping_resolves_aliases(sample_facility):
    integrator = DataIntegrator()
    result = integrator._normalize_facility(sample_facility)
    # "ED" should map to "EMERGENCY", "Medical Surgical" to "MED_SURG"
    wards = result["ward"].tolist()
    assert "EMERGENCY" in wards
    assert "MED_SURG" in wards
