"""
wait_time_analysis.py
---------------------
Analyzes patient wait times at each stage of the care journey.
Identifies bottlenecks and peak-demand windows for operational improvement.

Stages tracked:
  - ED Arrival → Triage
  - Triage → Physician Assignment
  - Physician Assignment → Bed Assignment
  - Bed Assignment → Discharge Order
  - Discharge Order → Actual Discharge
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import logging
from pathlib import Path


STAGE_COLS = {
    "triage_wait":          ("arrival_time",         "triage_time"),
    "physician_wait":       ("triage_time",           "physician_assign_time"),
    "bed_assignment_wait":  ("physician_assign_time", "bed_assign_time"),
    "lab_result_wait":      ("lab_order_time",        "lab_result_time"),
    "discharge_wait":       ("discharge_order_time",  "actual_discharge_time"),
}


def compute_stage_wait_times(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute wait times (in minutes) for each care stage.
    Only stages with both timestamp columns present are computed.
    """
    df = df.copy()
    computed = []

    for stage, (start_col, end_col) in STAGE_COLS.items():
        if start_col in df.columns and end_col in df.columns:
            df[stage + "_minutes"] = (
                pd.to_datetime(df[end_col]) - pd.to_datetime(df[start_col])
            ).dt.total_seconds() / 60
            # Clip negative values (data quality issues)
            df[stage + "_minutes"] = df[stage + "_minutes"].clip(lower=0)
            computed.append(stage)
            logging.info(f"[WAIT] Computed {stage}: avg = {df[stage+'_minutes'].mean():.1f} min")

    if not computed:
        logging.warning("[WAIT] No stage timestamp columns found. Check data schema.")

    return df


def bottleneck_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify which care stages have the highest average wait times.
    Returns ranked table of bottlenecks.
    """
    stage_cols = [c for c in df.columns if c.endswith("_minutes") and any(
        c.startswith(s) for s in STAGE_COLS.keys()
    )]

    if not stage_cols:
        logging.warning("[WAIT] No stage wait time columns found for bottleneck analysis.")
        return pd.DataFrame()

    summary = pd.DataFrame({
        "stage": [c.replace("_minutes", "") for c in stage_cols],
        "avg_wait_min": [df[c].mean() for c in stage_cols],
        "median_wait_min": [df[c].median() for c in stage_cols],
        "p90_wait_min": [df[c].quantile(0.90) for c in stage_cols],
        "pct_over_target": [
            (df[c] > get_target_minutes(c.replace("_minutes", ""))).mean() * 100
            for c in stage_cols
        ],
    }).sort_values("avg_wait_min", ascending=False).reset_index(drop=True)

    summary["rank"] = summary.index + 1
    summary["is_top_bottleneck"] = summary["rank"] <= 3

    logging.info(f"[WAIT] Bottleneck analysis complete. Top bottleneck: {summary.iloc[0]['stage']}")
    return summary


def get_target_minutes(stage: str) -> float:
    """Clinical target wait times by stage (in minutes)."""
    targets = {
        "triage_wait":          10,
        "physician_wait":       30,
        "bed_assignment_wait":  60,
        "lab_result_wait":      90,
        "discharge_wait":       30,
    }
    return targets.get(stage, 60)


def peak_demand_analysis(df: pd.DataFrame, time_col: str = "arrival_time") -> pd.DataFrame:
    """
    Identify peak demand windows by hour and day of week.
    Used to inform staffing adjustments.
    """
    if time_col not in df.columns:
        logging.warning(f"[WAIT] Column '{time_col}' not found.")
        return pd.DataFrame()

    df = df.copy()
    df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
    df["hour"] = df[time_col].dt.hour
    df["day_of_week"] = df[time_col].dt.day_name()

    peak_df = (
        df.groupby(["day_of_week", "hour"])
        .agg(patient_volume=("patient_id", "count"))
        .reset_index()
    )

    # Flag top 25% volume windows as peak
    threshold = peak_df["patient_volume"].quantile(0.75)
    peak_df["is_peak"] = peak_df["patient_volume"] >= threshold

    return peak_df


def plot_wait_time_heatmap(peak_df: pd.DataFrame, save_path: str = None) -> None:
    """
    Render a heatmap of patient volume by day and hour.
    Useful for staffing decisions.
    """
    if peak_df.empty:
        return

    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    pivot = peak_df.pivot_table(
        index="day_of_week", columns="hour", values="patient_volume", aggfunc="mean"
    ).reindex([d for d in day_order if d in peak_df["day_of_week"].unique()])

    fig, ax = plt.subplots(figsize=(14, 5))
    sns.heatmap(pivot, cmap="YlOrRd", linewidths=0.3, ax=ax,
                cbar_kws={"label": "Avg Patient Volume"})
    ax.set_title("Patient Arrival Volume — Day × Hour Heatmap", fontsize=14, pad=12)
    ax.set_xlabel("Hour of Day")
    ax.set_ylabel("")
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        logging.info(f"[WAIT] Heatmap saved to {save_path}")
    plt.show()


def generate_wait_time_report(df: pd.DataFrame) -> dict:
    """Run full wait time analysis and return all outputs."""
    df_with_waits = compute_stage_wait_times(df)
    bottlenecks = bottleneck_analysis(df_with_waits)
    peak_demand = peak_demand_analysis(df_with_waits)

    return {
        "detailed": df_with_waits,
        "bottlenecks": bottlenecks,
        "peak_demand": peak_demand,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sample = pd.read_csv("data/sample/patient_admissions.csv")
    results = generate_wait_time_report(sample)
    print("\nTop Bottlenecks:")
    print(results["bottlenecks"].to_string(index=False))
