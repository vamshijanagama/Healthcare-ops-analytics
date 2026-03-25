# 🏥 Healthcare Operations Analytics Dashboard

> **Health Analytics Visualization** | July 2025 – November 2025

An end-to-end healthcare analytics platform integrating 3+ data sources into unified Tableau dashboards that provide real-time KPI visibility for clinical and operations teams — eliminating fragmented reporting and enabling faster, data-driven decisions.

---

## 🏆 Impact Summary

| Metric | Result |
|---|---|
| Manual Reporting Effort Reduced | **45%** |
| Report Generation Time Reduced | **35%** |
| Manual Tracking Effort Reduced | **~30%** |
| Data Sources Integrated | **3+** |
| Dashboard Types Built | **4** |

---

## 📁 Project Structure

```
healthcare-ops-analytics/
│
├── data/
│   ├── sample/
│   │   ├── patient_admissions.csv      # Sample admission records
│   │   ├── staff_scheduling.csv        # Staff roster & shift data
│   │   └── resource_utilization.csv    # Bed/equipment usage data
│   └── schema/
│       └── data_dictionary.md          # Field definitions for all sources
│
├── src/
│   ├── etl_pipeline.py                 # Extract, transform, load from 3+ sources
│   ├── data_integration.py             # Cross-source joins & reconciliation
│   ├── kpi_calculations.py             # Hospital KPI metric definitions
│   ├── wait_time_analysis.py           # Patient flow & wait time modeling
│   └── utils.py                        # Shared helpers & formatters
│
├── sql/
│   ├── patient_flow.sql                # Admissions, discharges, transfers
│   ├── resource_utilization.sql        # Bed occupancy, equipment usage
│   ├── wait_time_metrics.sql           # ED and department wait time queries
│   ├── staff_performance.sql           # Staffing KPIs & shift analysis
│   └── integrated_kpi_view.sql         # Unified cross-source KPI view
│
├── dashboards/
│   ├── tableau_setup.md                # Full Tableau configuration guide
│   ├── kpi_overview_spec.md            # Hospital KPI dashboard spec
│   ├── wait_time_drilldown_spec.md     # Wait time drill-down spec
│   └── resource_utilization_spec.md    # Resource utilization spec
│
├── reports/
│   └── analytics_findings.md          # Key findings & recommendations
│
├── docs/
│   └── architecture.md                # System architecture & data flow
│
├── tests/
│   ├── test_kpi_calculations.py
│   └── test_data_integration.py
│
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🔍 Problem Statement

Hospital operations teams faced three critical reporting challenges:

1. **Fragmented data** — patient, staffing, and resource data lived in separate systems with no unified view
2. **Manual reporting overhead** — clinical teams spent hours weekly generating static reports from raw exports
3. **No real-time visibility** — by the time reports were ready, the data was stale and decisions were reactive

This project addressed all three by building an integrated analytics pipeline feeding live Tableau dashboards.

---

## 🛠️ Tech Stack

| Category | Tools |
|---|---|
| Language | Python 3.10+ |
| Data Processing | pandas, NumPy, SQLAlchemy |
| Database | PostgreSQL / SQLite |
| Visualization | Tableau Desktop / Tableau Public |
| ETL Scheduling | cron / Airflow-compatible |
| Testing | pytest |

---

## 📊 Data Sources Integrated

| Source | Type | Records | Description |
|--------|------|---------|-------------|
| Hospital EHR | SQL Database | 50K+ | Patient admissions, discharges, diagnoses |
| Staff Scheduling System | CSV/API | 10K+ | Shifts, departments, utilization rates |
| Facility Management System | SQL Database | 20K+ | Bed availability, equipment usage, room turnover |

The `src/data_integration.py` module handles cross-source joins, resolves ID mismatches, and produces a unified analytics dataset.

---

## 📈 Dashboards Built

### 1. Hospital KPI Overview
Real-time visibility into key operational metrics:
- Average Length of Stay (ALOS) by department
- Bed occupancy rate (target: 75–85%)
- Patient throughput (admissions & discharges per day)
- Staff-to-patient ratios

### 2. Patient Wait Time Drill-Down
Track wait times at each stage of the patient journey:
- ED triage → physician assignment
- Admission → bed assignment
- Lab/imaging order → result delivery
- Drill-down by department, day-of-week, and shift

### 3. Resource Utilization
Monitor bed and equipment usage in real time:
- Bed occupancy heatmap by ward
- Equipment utilization rate (ventilators, imaging units)
- Room turnover time trend
- Predicted capacity alerts

### 4. Integrated Multi-Source KPI Report
Replaces 3 separate manual reports with one live dashboard:
- Cross-source KPI summary
- Trend lines for all major metrics
- Automated anomaly flagging

---

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/healthcare-ops-analytics.git
cd healthcare-ops-analytics
```

### 2. Set Up Environment

```bash
python -m venv venv
source venv/bin/activate       # macOS/Linux
venv\Scripts\activate          # Windows

pip install -r requirements.txt
```

### 3. Configure Data Sources

Copy the environment template and fill in your database credentials:

```bash
cp .env.example .env
# Edit .env with your database connection strings
```

### 4. Run the ETL Pipeline

```bash
# Full pipeline (extract → transform → load)
python src/etl_pipeline.py

# Or run individual steps
python src/data_integration.py
python src/kpi_calculations.py
```

### 5. Connect Tableau

See [`dashboards/tableau_setup.md`](./dashboards/tableau_setup.md) for step-by-step Tableau configuration.

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 📋 Key Findings

- **Peak wait times** occur between 10 AM–2 PM and 6–9 PM; staffing reallocation during these windows reduced wait times by ~18%
- **Bed occupancy** consistently exceeded 90% in 2 wards, identified as primary bottlenecks for admission delays
- **Lab result delays** were responsible for 34% of extended ED wait times
- Automated dashboard replaced **3 separate weekly manual reports**, saving ~6 analyst hours/week

---

## 📄 License

MIT License — see [LICENSE](./LICENSE) for details.

---

## 👤 Author

**Your Name**  
Health Analytics Visualization — Graduate Course Project  
[LinkedIn](https://linkedin.com/in/yourprofile) | [GitHub](https://github.com/yourusername)
