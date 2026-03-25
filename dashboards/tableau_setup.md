# Tableau Dashboard Setup Guide

## Prerequisites

- Tableau Desktop 2023.1+ or Tableau Public
- Processed data from `data/processed/` (run ETL pipeline first)
- OR live database connection using credentials from `.env`

---

## Dashboard 1: Hospital KPI Overview

**Purpose:** Real-time header tiles and trend sparklines for clinical leadership.

**Data source:** `integrated_kpi_view_latest.csv` or `vw_integrated_hospital_kpis` (live DB)

### KPI Tiles to build

| Tile | Field | Format | Alert Threshold |
|------|-------|--------|----------------|
| Admissions Today | `admissions_today` | Integer | — |
| Avg LOS (7d) | `avg_los_hours_7d` | `0.0 hrs` | > 72 hrs |
| Bed Occupancy | `bed_occupancy_rate_pct` | `0.0%` | > 90% = Red |
| ED Triage Wait | `ed_avg_triage_wait_min_today` | `0 min` | > 10 min = Red |
| Staff on Shift | `staff_currently_on_shift` | Integer | < 20 = Yellow |
| Equipment Utilization | `avg_equipment_utilization_pct` | `0.0%` | > 90% = Red |

### Steps
1. Connect to `integrated_kpi_view_latest.csv`
2. Create a **Text Table** sheet for each KPI tile
3. Use calculated fields for color alerts:
   ```
   // Bed occupancy color
   IF [bed_occupancy_rate_pct] > 90 THEN "Red"
   ELSEIF [bed_occupancy_rate_pct] > 75 THEN "Yellow"
   ELSE "Green" END
   ```
4. Add **Trend Line** sparklines using `daily_summary_latest.csv` (30-day window)
5. Assemble tiles on a single dashboard with **Tiled** layout

---

## Dashboard 2: Patient Wait Time Drill-Down

**Purpose:** Identify bottlenecks at each stage of the patient journey.

**Data source:** `wait_time_metrics_latest.csv`

### Sheets to create

**Sheet A — Stage Comparison Bar Chart**
1. Drag `stage` to Columns, `avg_wait_min` to Rows
2. Add `p90_wait_min` as a second measure (dual axis)
3. Add reference lines for each stage target (from `get_target_minutes()`)
4. Color bars: Red if `avg_wait > target`, Green otherwise

**Sheet B — Heat Map: Volume by Day × Hour**
1. Drag `admission_hour` to Columns, `admission_dow` to Rows
2. Drag `patient_volume` to Color (use Orange-Red palette)
3. Order rows: Mon → Sun
4. Add annotation: "Peak periods highlighted"

**Sheet C — Department Drill-Down Filter**
1. Add `department` as a Dashboard Filter (applies to all sheets)
2. Users click a department → all wait time charts update

### Drill-Down Setup
1. In Dashboard, right-click the department filter → **Apply to worksheets → All using this data source**
2. Enable **Highlight Actions** so clicking a bar highlights related rows

---

## Dashboard 3: Resource Utilization

**Purpose:** Bed occupancy heatmap and equipment status for operations managers.

**Data source:** `resource_metrics_latest.csv`

### Sheets to create

**Sheet A — Bed Occupancy by Ward (Bar/Color)**
1. Drag `ward` to Rows, `occupancy_rate` to Columns
2. Color by `occupancy_flag` field:
   - 🔴 Critical (>90%) → Red
   - 🟡 High (75–90%) → Orange
   - 🟢 Normal (<75%) → Green
3. Add a reference band: 75%–85% target zone

**Sheet B — Equipment Utilization Table**
1. Drag `equipment_type` to Rows
2. Columns: `avg_equipment_utilization`, `units_near_capacity`, `units_in_maintenance`
3. Conditional formatting on `avg_equipment_utilization` (>90% = Red)

**Sheet C — Room Turnover Trend**
1. Line chart: `turnover_date` on X, `avg_room_turnover_min` on Y
2. Color by `ward`
3. Reference line at 30 minutes (target)

---

## Dashboard 4: Integrated Multi-Source KPI Report

**Purpose:** Replaces 3 separate manual reports with one live view.

**Data source:** JOIN of `hospital_kpis_latest.csv`, `resource_metrics_latest.csv`, `staff` data

### Layout
```
┌─────────────────────────────────────────────────┐
│  HEADER: Date | Last Refreshed | Alert Count     │
├────────────┬────────────┬────────────────────────┤
│ Admissions │ Bed Occ %  │  ED Wait Time Today    │
│  (# tile)  │  (gauge)   │  (bar by dept)         │
├────────────┴────────────┼────────────────────────┤
│ 30-Day Trend Sparklines │  Staffing Ratio Table  │
│ (LOS / Wait / Occupancy)│  by Department         │
└─────────────────────────┴────────────────────────┘
```

---

## Publishing to Tableau Server / Cloud

```
1. File → Publish Workbook → Select Project: "Hospital Operations"
2. Authentication: Embed credentials (for live DB) or schedule extract refresh
3. Permissions: View = Clinical Staff; Edit = Analytics Team; Admin = Managers
4. Refresh Schedule: Every 1 hour (or live connection for critical dashboards)
```

---

## Live Database Connection

For real-time data (recommended for production):

1. Connect → PostgreSQL → enter credentials from `.env`
2. Use **Custom SQL** → paste from `sql/integrated_kpi_view.sql`
3. Set connection to **Live** (not Extract)
4. Add a **Data Source Filter**: `snapshot_date = TODAY()` to limit query size

> **Performance tip:** For 50K+ row datasets, use Extract with hourly refresh rather than a Live connection to keep dashboard load times under 3 seconds.
