# Data Dictionary

This document defines all fields across the three integrated data sources.

---

## Source 1: Patient Admissions (EHR)

**File:** `data/sample/patient_admissions.csv`

| Field | Type | Description |
|-------|------|-------------|
| `patient_id` | string | Unique patient identifier |
| `admission_date` | datetime | Date and time patient was admitted |
| `discharge_date` | datetime | Date and time of discharge (null if still admitted) |
| `department` | string | Admitting department (EMERGENCY, ICU, MED_SURG, PEDS) |
| `diagnosis_code` | string | ICD-10 primary diagnosis code |
| `attending_physician` | string | Name of attending physician |
| `admission_type` | string | Emergency / Elective / Urgent |
| `insurance_type` | string | Medicare / Medicaid / Private / Uninsured |
| `bed_id` | string | Assigned bed identifier (links to Facility source) |
| `arrival_time` | datetime | When patient physically arrived |
| `triage_time` | datetime | When triage assessment was completed |
| `physician_assign_time` | datetime | When physician was assigned |
| `bed_assign_time` | datetime | When bed was assigned |
| `lab_order_time` | datetime | When lab tests were ordered |
| `lab_result_time` | datetime | When lab results were returned |
| `discharge_order_time` | datetime | When discharge order was written |
| `actual_discharge_time` | datetime | When patient physically left |

**Derived fields (computed in pipeline):**
| Field | Formula |
|-------|---------|
| `los_hours` | `discharge_date - admission_date` in hours |
| `triage_wait_minutes` | `triage_time - arrival_time` in minutes |
| `physician_wait_minutes` | `physician_assign_time - triage_time` in minutes |
| `bed_wait_minutes` | `bed_assign_time - physician_assign_time` in minutes |
| `lab_wait_minutes` | `lab_result_time - lab_order_time` in minutes |
| `discharge_wait_minutes` | `actual_discharge_time - discharge_order_time` in minutes |

---

## Source 2: Staff Scheduling

**File:** `data/sample/staff_scheduling.csv`

| Field | Type | Description |
|-------|------|-------------|
| `employee_id` | string | Unique employee identifier |
| `employee_name` | string | Employee full name |
| `role` | string | RN / MD / NP / Technician |
| `department` | string | Assigned department |
| `shift_start` | datetime | Shift start time |
| `shift_end` | datetime | Shift end time |
| `shift_type` | string | Day / Evening / Night |
| `overtime_hours` | float | Overtime hours worked this shift |
| `shift_filled` | boolean | Whether minimum staffing was met |
| `staff_count` | integer | Total staff on shift in this department |
| `min_required_staff` | integer | Minimum required for safe operations |

---

## Source 3: Resource Utilization (Facility)

**File:** `data/sample/resource_utilization.csv`

| Field | Type | Description |
|-------|------|-------------|
| `bed_id` | string | Unique bed identifier (links to EHR source) |
| `ward` | string | Ward name (EMERGENCY, ICU, MED_SURG, PEDS) |
| `room_number` | string | Physical room number |
| `status` | string | occupied / available / cleaning / maintenance |
| `last_occupied` | datetime | Last time bed was in use |
| `equipment_id` | string | Equipment identifier (nullable for beds without equipment) |
| `equipment_type` | string | Ventilator / Monitor / MRI / CT Scanner / X-Ray / Ultrasound |
| `equipment_utilization_pct` | float | % of time equipment was in use today |
| `equipment_status` | string | available / maintenance |
| `room_turnover_minutes` | integer | Minutes to clean/prepare room after discharge |
| `snapshot_date` | date | Date this record was captured |

---

## KPI Definitions

| KPI | Formula | Target |
|-----|---------|--------|
| **Average Length of Stay (ALOS)** | Mean of `los_hours / 24` | Varies by department |
| **Bed Occupancy Rate** | `occupied_beds / total_beds × 100` | 75–85% |
| **ED Triage Wait** | Mean of `triage_wait_minutes` | ≤ 10 minutes |
| **Physician Assignment Wait** | Mean of `physician_wait_minutes` | ≤ 30 minutes |
| **Staff-to-Patient Ratio** | `staff_on_shift / patients_in_department` | ≥ 0.25 |
| **Room Turnover Time** | Mean of `room_turnover_minutes` | ≤ 30 minutes |
| **Equipment Utilization** | Mean of `equipment_utilization_pct` | 70–85% |
| **Readmission Rate (30-day)** | `readmitted_within_30d / total_discharged × 100` | < 15% |
