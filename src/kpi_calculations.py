"""
kpi_calculations.py
-------------------
Computes all hospital operational KPIs from the integrated dataset.
These metrics feed directly into Tableau dashboard fields.

Key KPIs:
  - Average Length of Stay (ALOS)
  - Bed Occupancy Rate
  - Patient Throughput
  - Staff-to-Patient Ratio
  - Average Wait Time by Department
  - Room Turnover Time
  - Equipment Utilization Rate
"""

import pandas as pd
import numpy as np
import logging


class KPICalculator:
    """Computes hospital KPIs from the integrated analytics dataset."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()

    # ------------------------------------------------------------------
    # 1. Hospital-level KPIs
    # ------------------------------------------------------------------

    def compute_hospital_kpis(self) -> pd.DataFrame:
        """Aggregate KPIs at the hospital and department level."""
        df = self.df

        group_cols = ["department"]
        if "admission_date_only" in df.columns:
            group_cols.append("admission_date_only")

        agg_dict = {}

        if "patient_id" in df.columns:
            agg_dict["total_admissions"] = ("patient_id", "count")

        if "los_hours" in df.columns:
            agg_dict["avg_los_hours"] = ("los_hours", "mean")
            agg_dict["median_los_hours"] = ("los_hours", "median")

        if "wait_time_hours" in df.columns:
            agg_dict["avg_wait_time_hours"] = ("wait_time_hours", "mean")
            agg_dict["p90_wait_time_hours"] = ("wait_time_hours", lambda x: x.quantile(0.90))

        if "staff_to_patient_ratio" in df.columns:
            agg_dict["avg_staff_ratio"] = ("staff_to_patient_ratio", "mean")

        if not agg_dict:
            logging.warning("[KPI] No KPI columns found — returning raw data.")
            return df

        kpis = df.groupby(group_cols).agg(**agg_dict).reset_index()

        # Flag departments below target thresholds
        if "avg_wait_time_hours" in kpis.columns:
            kpis["wait_time_flag"] = kpis["avg_wait_time_hours"].apply(
                lambda x: "⚠️ Above Target" if x > 4 else "✅ On Target"
            )
        if "avg_staff_ratio" in kpis.columns:
            kpis["staffing_flag"] = kpis["avg_staff_ratio"].apply(
                lambda x: "⚠️ Understaffed" if x < 0.25 else "✅ Adequate"
            )

        logging.info(f"[KPI] Hospital KPIs computed: {len(kpis):,} department-day rows.")
        return kpis

    # ------------------------------------------------------------------
    # 2. Wait time metrics (drill-down)
    # ------------------------------------------------------------------

    def compute_wait_time_metrics(self) -> pd.DataFrame:
        """
        Drill-down wait time analysis by department, hour, and day of week.
        Powers the Tableau wait time drill-down dashboard.
        """
        df = self.df

        if "wait_time_hours" not in df.columns:
            logging.warning("[KPI] wait_time_hours not in dataset. Skipping.")
            return pd.DataFrame()

        group_cols = [c for c in ["department", "admission_dow", "admission_hour"] if c in df.columns]

        wait_metrics = (
            df.groupby(group_cols)["wait_time_hours"]
            .agg(
                avg_wait="mean",
                median_wait="median",
                p90_wait=lambda x: x.quantile(0.90),
                max_wait="max",
                patient_volume="count",
            )
            .reset_index()
        )

        # Peak hour flag (top quartile of avg wait)
        threshold = wait_metrics["avg_wait"].quantile(0.75)
        wait_metrics["is_peak_period"] = wait_metrics["avg_wait"] >= threshold

        logging.info(f"[KPI] Wait time metrics computed: {len(wait_metrics):,} rows.")
        return wait_metrics

    # ------------------------------------------------------------------
    # 3. Resource utilization metrics
    # ------------------------------------------------------------------

    def compute_resource_metrics(self) -> pd.DataFrame:
        """
        Bed occupancy rate and equipment utilization by ward/department.
        Powers the resource utilization dashboard.
        """
        df = self.df

        group_cols = [c for c in ["ward", "department", "admission_date_only"] if c in df.columns]
        if not group_cols:
            return pd.DataFrame()

        agg_dict = {}
        if "bed_id" in df.columns:
            agg_dict["beds_occupied"] = ("bed_id", "nunique")
        if "equipment_utilization_pct" in df.columns:
            agg_dict["avg_equipment_utilization"] = ("equipment_utilization_pct", "mean")
        if "room_turnover_minutes" in df.columns:
            agg_dict["avg_room_turnover_min"] = ("room_turnover_minutes", "mean")

        if not agg_dict:
            return pd.DataFrame()

        resource_df = df.groupby(group_cols).agg(**agg_dict).reset_index()

        # Occupancy flag
        if "beds_occupied" in resource_df.columns:
            total_beds_per_ward = df.groupby("ward")["bed_id"].nunique().to_dict() if "ward" in df.columns else {}
            resource_df["occupancy_rate"] = resource_df.apply(
                lambda r: r["beds_occupied"] / max(total_beds_per_ward.get(r.get("ward", ""), 1), 1),
                axis=1
            )
            resource_df["occupancy_flag"] = resource_df["occupancy_rate"].apply(
                lambda x: "🔴 Critical (>90%)" if x > 0.90
                else ("🟡 High (75-90%)" if x > 0.75
                else "🟢 Normal (<75%)")
            )

        logging.info(f"[KPI] Resource metrics computed: {len(resource_df):,} rows.")
        return resource_df

    # ------------------------------------------------------------------
    # 4. Daily summary (dashboard header KPIs)
    # ------------------------------------------------------------------

    def compute_daily_summary(self) -> pd.DataFrame:
        """One-row-per-day summary for dashboard header tiles."""
        df = self.df

        if "admission_date_only" not in df.columns:
            return pd.DataFrame()

        agg_dict = {}
        if "patient_id" in df.columns:
            agg_dict["total_admissions"] = ("patient_id", "count")
            agg_dict["unique_patients"] = ("patient_id", "nunique")
        if "los_hours" in df.columns:
            agg_dict["avg_los_hours"] = ("los_hours", "mean")
        if "wait_time_hours" in df.columns:
            agg_dict["avg_wait_time_hours"] = ("wait_time_hours", "mean")
        if "bed_id" in df.columns:
            agg_dict["beds_in_use"] = ("bed_id", "nunique")

        if not agg_dict:
            return pd.DataFrame()

        daily = df.groupby("admission_date_only").agg(**agg_dict).reset_index()
        daily["avg_los_days"] = daily.get("avg_los_hours", pd.Series(0)) / 24

        logging.info(f"[KPI] Daily summary: {len(daily)} days.")
        return daily
