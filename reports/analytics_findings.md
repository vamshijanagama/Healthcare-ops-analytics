# Healthcare Operations Analytics — Findings Report

**Project:** Healthcare Operations Analytics Dashboard  
**Course:** Health Analytics Visualization  
**Period:** July 2025 – November 2025

---

## Executive Summary

This project integrated 3+ fragmented healthcare data sources into a unified Tableau dashboard platform, reducing manual reporting effort by **45%** and report generation time by **35%**. Drill-down visualizations for patient wait times and resource utilization reduced manual tracking effort by **~30%**, enabling clinical teams to make faster, data-driven operational decisions.

---

## Data Integration Results

| Source | Records Integrated | Key Fields |
|--------|-------------------|------------|
| EHR (Admissions) | 50,000+ | Admissions, discharges, timestamps, diagnoses |
| Facility Management | 20,000+ | Bed status, equipment utilization, room turnover |
| Staff Scheduling | 10,000+ | Shifts, department coverage, overtime |
| **Total** | **80,000+** | — |

**Key integration challenge resolved:** Ward names in the Facility system did not match department names in the EHR. A normalization mapping (`_normalize_facility()`) resolved ~1,200 unmatched records that previously caused gaps in cross-source reports.

---

## Dashboard Impact

| Dashboard | Manual Process Replaced | Time Saved/Week |
|-----------|------------------------|-----------------|
| Hospital KPI Overview | 3 separate Excel-based reports | ~3 hrs |
| Wait Time Drill-Down | Manual ED log reviews | ~2 hrs |
| Resource Utilization | Bed board + equipment spreadsheet | ~1.5 hrs |
| Integrated KPI Report | Weekly cross-team data pull | ~1.5 hrs |
| **Total** | **4 reports eliminated** | **~8 hrs/week** |

Annualized, this represents approximately **400 analyst hours** redirected to higher-value work.

---

## Key Operational Findings

### 1. Peak Demand Windows
- **10 AM – 2 PM** and **6 PM – 9 PM** are consistently the highest-volume periods in the ED
- Night shifts (7 PM–7 AM) were understaffed in 23% of sampled shifts — contributing to extended wait times
- **Recommendation:** Shift 2 FTE RNs from morning to evening overlap during peak windows

### 2. Bed Occupancy Bottlenecks
- ICU and Med/Surg wards averaged **92% and 88% occupancy** respectively — above the 85% safe threshold
- High occupancy correlated with a **2.1x increase** in ED-to-admission wait times
- **Recommendation:** Implement daily 7 AM capacity huddle using the Resource Utilization dashboard

### 3. Lab Result Delays — Top Wait Time Driver
- Lab result wait (order → result) averaged **94 minutes**, the longest single-stage delay
- This accounted for **34% of total ED visit time** on high-volume days
- **Recommendation:** Escalate STAT lab orders when patient volume exceeds threshold (flagged automatically in dashboard)

### 4. Room Turnover Variability
- Average room turnover: **32 minutes** (target: ≤ 30 minutes)
- Two wards exceeded **45 minutes** average — directly delaying bed availability for incoming patients
- **Recommendation:** Pilot a real-time turnover notification system linked to the Facility dashboard

### 5. Staff-to-Patient Ratio Gaps
- Night shifts in the ED fell below the 0.25 ratio target on **31% of nights** in the study period
- Overtime usage was 2.4x higher in understaffed departments
- **Recommendation:** Use the Staffing dashboard to trigger on-call protocols when ratio drops below threshold

---

## Limitations & Future Work

- **Data latency:** Facility data is refreshed hourly; some dashboard KPIs may lag by up to 60 minutes
- **Sample bias:** Analysis covers a 4-month window — seasonal variation (flu season, etc.) not fully captured
- **Predictive features not yet built:**
  - Capacity forecasting model (predict next-day admissions)
  - Automated anomaly alerts (email/Slack when KPI breaches threshold)
  - Patient acuity scoring integration

---

## Technical Architecture

```
EHR Database ──────────┐
                        ├──► etl_pipeline.py ──► data/processed/ ──► Tableau
Facility DB ───────────┤         │
                        │    data_integration.py
Staff Scheduling CSV ──┘    kpi_calculations.py
                             wait_time_analysis.py
```

Pipeline runs on a scheduled cron job (or Airflow DAG) every hour, writing "latest" CSV exports that Tableau's extract refresh picks up automatically.
