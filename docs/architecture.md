# System Architecture & Data Flow

## Overview

The Healthcare Operations Analytics platform follows a standard **ETL → Store → Visualize** pattern, designed to be run on a schedule and feed Tableau dashboards with fresh data.

---

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        DATA SOURCES                             │
│                                                                 │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │  EHR Database│  │ Facility Mgmt DB │  │ Staff Scheduling │  │
│  │  (PostgreSQL)│  │  (PostgreSQL)    │  │  (CSV / API)     │  │
│  └──────┬───────┘  └────────┬─────────┘  └────────┬─────────┘  │
└─────────┼───────────────────┼─────────────────────┼────────────┘
          │                   │                     │
          └───────────────────┼─────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     ETL PIPELINE (Python)                       │
│                                                                 │
│   etl_pipeline.py                                               │
│     ├── extract_ehr_data()        → raw EHR DataFrame           │
│     ├── extract_facility_data()   → raw Facility DataFrame      │
│     └── extract_staff_data()      → raw Staff DataFrame         │
│                                                                 │
│   data_integration.py                                           │
│     ├── _normalize_ehr()          → clean EHR schema            │
│     ├── _normalize_facility()     → clean Facility schema       │
│     ├── _normalize_staff()        → clean Staff schema          │
│     └── merge_all()               → unified DataFrame           │
│                                                                 │
│   kpi_calculations.py                                           │
│     ├── compute_hospital_kpis()   → KPI summary table           │
│     ├── compute_wait_time_metrics()→ wait time drill-down       │
│     ├── compute_resource_metrics()→ bed/equipment metrics       │
│     └── compute_daily_summary()   → dashboard header tiles      │
│                                                                 │
│   wait_time_analysis.py                                         │
│     ├── compute_stage_wait_times()→ per-stage wait columns      │
│     ├── bottleneck_analysis()     → ranked bottleneck table     │
│     └── peak_demand_analysis()    → day×hour volume heatmap     │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA STORAGE (Processed)                     │
│                                                                 │
│   data/processed/                                               │
│     ├── hospital_kpis_latest.csv                                │
│     ├── wait_time_metrics_latest.csv                            │
│     ├── resource_metrics_latest.csv                             │
│     ├── daily_summary_latest.csv                                │
│     └── integrated_dataset_latest.csv                          │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TABLEAU DASHBOARDS                           │
│                                                                 │
│   1. Hospital KPI Overview         (header tiles + sparklines)  │
│   2. Patient Wait Time Drill-Down  (stage bars + heatmap)       │
│   3. Resource Utilization          (bed heatmap + equipment)    │
│   4. Integrated Multi-Source KPI   (replaces 3 manual reports)  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Scheduling

The pipeline is designed to run on a cron schedule:

```cron
# Run every hour, Mon–Sun
0 * * * * cd /path/to/project && python src/etl_pipeline.py >> logs/etl.log 2>&1
```

Or as an Airflow DAG (compatible structure — each `extract_*` and `transform` step maps to a task).

---

## Environment Requirements

- Python 3.10+
- PostgreSQL 14+ (for live DB mode)
- Tableau Desktop 2023.1+ or Tableau Server/Cloud
- 4GB RAM recommended for 80K+ record processing
