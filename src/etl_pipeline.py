"""
etl_pipeline.py
---------------
Orchestrates the full Extract → Transform → Load pipeline for
Healthcare Operations Analytics.

Integrates 3 data sources:
  1. EHR Database        — patient admissions, diagnoses, discharges
  2. Facility Management — bed availability, room status, equipment
  3. Staff Scheduling    — shifts, departments, coverage ratios

Run:
    python src/etl_pipeline.py
    python src/etl_pipeline.py --source ehr          # single source
    python src/etl_pipeline.py --dry-run             # validate only
"""

import argparse
import logging
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
from data_integration import DataIntegrator
from kpi_calculations import KPICalculator
from utils import setup_logging, timer, load_env

OUTPUT_DIR = Path("data/processed")
LOG_DIR = Path("logs")


def extract_ehr_data(conn_string: str) -> pd.DataFrame:
    """
    Extract patient admission and discharge records from EHR database.
    Falls back to sample CSV if database is unavailable.
    """
    try:
        from sqlalchemy import create_engine, text
        engine = create_engine(conn_string)
        query = """
            SELECT
                patient_id, admission_date, discharge_date,
                department, diagnosis_code, attending_physician,
                admission_type, insurance_type, bed_id
            FROM admissions
            WHERE admission_date >= CURRENT_DATE - INTERVAL '90 days'
        """
        df = pd.read_sql(text(query), engine)
        logging.info(f"[EHR] Extracted {len(df):,} admission records.")
    except Exception as e:
        logging.warning(f"[EHR] DB unavailable ({e}). Loading sample data.")
        df = pd.read_csv("data/sample/patient_admissions.csv", parse_dates=["admission_date", "discharge_date"])
    return df


def extract_facility_data(conn_string: str) -> pd.DataFrame:
    """
    Extract bed occupancy and resource utilization from Facility Management System.
    """
    try:
        from sqlalchemy import create_engine, text
        engine = create_engine(conn_string)
        query = """
            SELECT
                bed_id, ward, room_number, status,
                last_occupied, equipment_id, equipment_type,
                equipment_utilization_pct, room_turnover_minutes
            FROM facility_resources
            WHERE snapshot_date = CURRENT_DATE
        """
        df = pd.read_sql(text(query), engine)
        logging.info(f"[FACILITY] Extracted {len(df):,} resource records.")
    except Exception as e:
        logging.warning(f"[FACILITY] DB unavailable ({e}). Loading sample data.")
        df = pd.read_csv("data/sample/resource_utilization.csv")
    return df


def extract_staff_data(filepath: str) -> pd.DataFrame:
    """
    Extract staff scheduling data from CSV export or API.
    """
    try:
        df = pd.read_csv(filepath, parse_dates=["shift_start", "shift_end"])
        logging.info(f"[STAFF] Loaded {len(df):,} shift records from {filepath}.")
    except FileNotFoundError:
        logging.warning(f"[STAFF] File not found at {filepath}. Loading sample data.")
        df = pd.read_csv("data/sample/staff_scheduling.csv", parse_dates=["shift_start", "shift_end"])
    return df


def transform(ehr_df: pd.DataFrame, facility_df: pd.DataFrame, staff_df: pd.DataFrame) -> dict:
    """Integrate and transform all three data sources."""
    integrator = DataIntegrator()
    integrated = integrator.merge_all(ehr_df, facility_df, staff_df)

    calculator = KPICalculator(integrated)
    kpis = {
        "integrated_dataset": integrated,
        "hospital_kpis": calculator.compute_hospital_kpis(),
        "wait_time_metrics": calculator.compute_wait_time_metrics(),
        "resource_metrics": calculator.compute_resource_metrics(),
        "daily_summary": calculator.compute_daily_summary(),
    }
    return kpis


def load(kpis: dict, output_dir: Path = OUTPUT_DIR) -> None:
    """Save all transformed datasets to the output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")

    for name, df in kpis.items():
        if isinstance(df, pd.DataFrame):
            path = output_dir / f"{name}_{timestamp}.csv"
            df.to_csv(path, index=False)
            logging.info(f"[LOAD] Saved {name} → {path} ({len(df):,} rows)")

    # Also write "latest" versions (no timestamp) for Tableau live connection
    for name, df in kpis.items():
        if isinstance(df, pd.DataFrame):
            df.to_csv(output_dir / f"{name}_latest.csv", index=False)

    logging.info(f"[LOAD] All datasets written to {output_dir}/")


def run_pipeline(args) -> None:
    """Full ETL orchestration."""
    setup_logging(LOG_DIR)
    env = load_env()

    logging.info("=" * 55)
    logging.info("  Healthcare Operations Analytics — ETL Pipeline")
    logging.info(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("=" * 55)

    start = time.time()

    # EXTRACT
    logging.info("\n[STEP 1/3] EXTRACT")
    ehr_df = extract_ehr_data(env.get("EHR_CONN", ""))
    facility_df = extract_facility_data(env.get("FACILITY_CONN", ""))
    staff_df = extract_staff_data(env.get("STAFF_DATA_PATH", "data/sample/staff_scheduling.csv"))

    if args.dry_run:
        logging.info("[DRY RUN] Extraction complete. Skipping transform & load.")
        return

    # TRANSFORM
    logging.info("\n[STEP 2/3] TRANSFORM & INTEGRATE")
    kpis = transform(ehr_df, facility_df, staff_df)

    # LOAD
    logging.info("\n[STEP 3/3] LOAD")
    load(kpis)

    elapsed = round(time.time() - start, 1)
    logging.info(f"\n✅ Pipeline complete in {elapsed}s.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Healthcare Ops Analytics ETL")
    parser.add_argument("--source", choices=["ehr", "facility", "staff", "all"], default="all")
    parser.add_argument("--dry-run", action="store_true", help="Extract only, no write")
    args = parser.parse_args()
    run_pipeline(args)
