"""
data_integration.py
--------------------
Handles cross-source data joining, ID reconciliation, and schema
normalization across 3 healthcare data sources:
  - EHR (patient admissions)
  - Facility Management (beds, equipment)
  - Staff Scheduling (shifts, departments)
"""

import pandas as pd
import numpy as np
import logging
from typing import Optional


class DataIntegrator:
    """
    Merges and reconciles data from multiple healthcare systems
    into a single analytics-ready dataset.
    """

    def merge_all(
        self,
        ehr_df: pd.DataFrame,
        facility_df: pd.DataFrame,
        staff_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Full integration pipeline:
        1. Normalize schemas
        2. Link admissions to beds
        3. Link admissions to shift coverage
        4. Compute derived fields
        """
        logging.info("[INTEGRATE] Starting cross-source merge...")

        ehr_clean = self._normalize_ehr(ehr_df)
        facility_clean = self._normalize_facility(facility_df)
        staff_clean = self._normalize_staff(staff_df)

        # Join admissions to bed/resource data
        merged = ehr_clean.merge(
            facility_clean[["bed_id", "ward", "room_turnover_minutes", "equipment_utilization_pct"]],
            on="bed_id",
            how="left"
        )

        # Join to staff coverage (match on department + admission date)
        staff_coverage = self._compute_staff_coverage(staff_clean)
        merged = merged.merge(
            staff_coverage,
            on=["department", "admission_date_only"],
            how="left"
        )

        # Derived fields
        merged = self._add_derived_fields(merged)

        logging.info(f"[INTEGRATE] Final dataset: {len(merged):,} rows, {merged.shape[1]} columns.")
        return merged

    # ------------------------------------------------------------------
    # Normalization helpers
    # ------------------------------------------------------------------

    def _normalize_ehr(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize EHR column names and types."""
        df = df.copy()
        df.columns = [c.lower().strip() for c in df.columns]

        if "admission_date" in df.columns:
            df["admission_date"] = pd.to_datetime(df["admission_date"], errors="coerce")
        if "discharge_date" in df.columns:
            df["discharge_date"] = pd.to_datetime(df["discharge_date"], errors="coerce")

        # Length of Stay in hours
        if "admission_date" in df.columns and "discharge_date" in df.columns:
            df["los_hours"] = (
                df["discharge_date"] - df["admission_date"]
            ).dt.total_seconds() / 3600

        df["admission_date_only"] = df["admission_date"].dt.date
        df["department"] = df.get("department", pd.Series("UNKNOWN", index=df.index)).str.upper().str.strip()

        logging.info(f"[EHR] Normalized: {len(df):,} records.")
        return df

    def _normalize_facility(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize Facility Management schema."""
        df = df.copy()
        df.columns = [c.lower().strip() for c in df.columns]

        # Normalize ward names to match EHR department names
        ward_map = {
            "ed": "EMERGENCY",
            "emergency dept": "EMERGENCY",
            "icu": "ICU",
            "intensive care": "ICU",
            "med/surg": "MED_SURG",
            "medical surgical": "MED_SURG",
        }
        if "ward" in df.columns:
            df["ward"] = df["ward"].str.lower().str.strip().map(ward_map).fillna(df["ward"].str.upper())

        logging.info(f"[FACILITY] Normalized: {len(df):,} records.")
        return df

    def _normalize_staff(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize staff scheduling schema."""
        df = df.copy()
        df.columns = [c.lower().strip() for c in df.columns]

        if "shift_start" in df.columns:
            df["shift_start"] = pd.to_datetime(df["shift_start"], errors="coerce")
            df["shift_date"] = df["shift_start"].dt.date

        df["department"] = df.get("department", pd.Series("UNKNOWN", index=df.index)).str.upper().str.strip()

        logging.info(f"[STAFF] Normalized: {len(df):,} records.")
        return df

    def _compute_staff_coverage(self, staff_df: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate staff per department per day.
        Returns staff_count and staff-to-patient ratio placeholder.
        """
        if "shift_date" not in staff_df.columns or "department" not in staff_df.columns:
            return pd.DataFrame(columns=["department", "admission_date_only", "staff_on_shift"])

        coverage = (
            staff_df.groupby(["department", "shift_date"])
            .agg(staff_on_shift=("employee_id", "nunique"))
            .reset_index()
            .rename(columns={"shift_date": "admission_date_only"})
        )
        return coverage

    def _add_derived_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add computed analytics fields."""
        # Wait time proxy: time from admission to first recorded event
        if "first_event_time" in df.columns and "admission_date" in df.columns:
            df["wait_time_hours"] = (
                pd.to_datetime(df["first_event_time"]) - df["admission_date"]
            ).dt.total_seconds() / 3600

        # Staff-to-patient ratio
        if "staff_on_shift" in df.columns:
            daily_patients = (
                df.groupby(["department", "admission_date_only"])["patient_id"]
                .transform("count")
            )
            df["staff_to_patient_ratio"] = df["staff_on_shift"] / daily_patients.clip(lower=1)

        # Admission day of week (for pattern analysis)
        if "admission_date" in df.columns:
            df["admission_dow"] = df["admission_date"].dt.day_name()
            df["admission_hour"] = df["admission_date"].dt.hour

        return df
