"""
utils.py
--------
Shared utility functions for the Healthcare Operations Analytics pipeline.
"""

import logging
import os
import time
from contextlib import contextmanager
from pathlib import Path
from functools import wraps

import pandas as pd


def setup_logging(log_dir: Path = Path("logs"), level: str = "INFO") -> None:
    """Configure file + console logging."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "etl_pipeline.log"

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(),
        ]
    )


def load_env() -> dict:
    """Load environment variables from .env file."""
    from dotenv import load_dotenv
    load_dotenv()
    return {
        "EHR_CONN": _build_conn_string("EHR"),
        "FACILITY_CONN": _build_conn_string("FACILITY"),
        "STAFF_DATA_PATH": os.getenv("STAFF_DATA_PATH", "data/sample/staff_scheduling.csv"),
    }


def _build_conn_string(prefix: str) -> str:
    host = os.getenv(f"{prefix}_DB_HOST", "")
    port = os.getenv(f"{prefix}_DB_PORT", "5432")
    name = os.getenv(f"{prefix}_DB_NAME", "")
    user = os.getenv(f"{prefix}_DB_USER", "")
    pw   = os.getenv(f"{prefix}_DB_PASSWORD", "")
    if not host:
        return ""
    return f"postgresql://{user}:{pw}@{host}:{port}/{name}"


def timer(func):
    """Decorator to log function execution time."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = round(time.time() - start, 2)
        logging.info(f"[TIMER] {func.__name__} completed in {elapsed}s")
        return result
    return wrapper


def validate_dataframe(df: pd.DataFrame, required_cols: list, name: str = "DataFrame") -> bool:
    """Check that required columns are present."""
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        logging.warning(f"[VALIDATE] {name} is missing columns: {missing}")
        return False
    logging.info(f"[VALIDATE] {name} passed validation ({len(df):,} rows).")
    return True


def summarize_dataframe(df: pd.DataFrame, name: str = "Dataset") -> None:
    """Log a quick profile of a dataframe."""
    logging.info(f"\n[PROFILE] {name}")
    logging.info(f"  Shape    : {df.shape}")
    logging.info(f"  Columns  : {list(df.columns)}")
    nulls = df.isnull().sum()
    if nulls.any():
        logging.info(f"  Nulls    : {nulls[nulls > 0].to_dict()}")
    else:
        logging.info("  Nulls    : None")
