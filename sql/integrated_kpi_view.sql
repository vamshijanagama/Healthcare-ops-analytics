-- ============================================================
-- integrated_kpi_view.sql
-- Unified cross-source KPI view powering the main Tableau
-- dashboard header tiles and trend charts.
-- Replaces 3 separate manual reports.
-- ============================================================

-- -----------------------------------------------------------
-- Master KPI view (EHR + Facility + Staffing)
-- -----------------------------------------------------------
CREATE OR REPLACE VIEW vw_integrated_hospital_kpis AS
SELECT
    CURRENT_DATE                            AS report_date,

    -- ── Patient Throughput (EHR) ──────────────────────────
    (SELECT COUNT(*) FROM admissions
     WHERE DATE(admission_date) = CURRENT_DATE)
                                            AS admissions_today,

    (SELECT COUNT(*) FROM admissions
     WHERE DATE(discharge_date) = CURRENT_DATE)
                                            AS discharges_today,

    (SELECT ROUND(AVG(
         EXTRACT(EPOCH FROM (discharge_date - admission_date)) / 3600
     ), 1)
     FROM admissions
     WHERE discharge_date >= CURRENT_DATE - INTERVAL '7 days')
                                            AS avg_los_hours_7d,

    -- ── Bed Occupancy (Facility) ──────────────────────────
    (SELECT ROUND(
        SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END)
        * 100.0 / NULLIF(COUNT(*), 0)
     , 1)
     FROM facility_resources
     WHERE snapshot_date = CURRENT_DATE)    AS bed_occupancy_rate_pct,

    (SELECT COUNT(*) FROM facility_resources
     WHERE status = 'available'
       AND snapshot_date = CURRENT_DATE)    AS available_beds_now,

    -- ── Wait Times (EHR — ED) ─────────────────────────────
    (SELECT ROUND(AVG(
         EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60
     ), 1)
     FROM admissions
     WHERE DATE(arrival_time) = CURRENT_DATE
       AND department = 'EMERGENCY')        AS ed_avg_triage_wait_min_today,

    -- ── Staffing (Scheduling) ─────────────────────────────
    (SELECT COUNT(DISTINCT employee_id)
     FROM staff_scheduling
     WHERE CURRENT_TIMESTAMP BETWEEN shift_start AND shift_end)
                                            AS staff_currently_on_shift,

    (SELECT ROUND(
        COUNT(DISTINCT employee_id) * 1.0
        / NULLIF(
            (SELECT COUNT(*) FROM admissions
             WHERE discharge_date IS NULL),
        0), 3)
     FROM staff_scheduling
     WHERE CURRENT_TIMESTAMP BETWEEN shift_start AND shift_end)
                                            AS current_staff_to_patient_ratio,

    -- ── Equipment (Facility) ──────────────────────────────
    (SELECT ROUND(AVG(equipment_utilization_pct), 1)
     FROM facility_resources
     WHERE snapshot_date = CURRENT_DATE
       AND equipment_id IS NOT NULL)        AS avg_equipment_utilization_pct,

    -- ── Report metadata ───────────────────────────────────
    NOW()                                   AS last_refreshed;


-- -----------------------------------------------------------
-- Weekly KPI trend (for sparklines in Tableau)
-- -----------------------------------------------------------
SELECT
    dates.report_date,
    COUNT(DISTINCT a.patient_id)            AS daily_admissions,
    ROUND(AVG(EXTRACT(EPOCH FROM (a.discharge_date - a.admission_date)) / 3600), 1)
                                            AS avg_los_hours,
    ROUND(AVG(EXTRACT(EPOCH FROM (a.triage_time - a.arrival_time)) / 60), 1)
                                            AS avg_ed_triage_wait_min,
    MAX(occ.bed_occupancy_rate_pct)         AS bed_occupancy_pct,
    COUNT(DISTINCT s.employee_id)           AS avg_staff_per_day
FROM (
    SELECT generate_series(
        CURRENT_DATE - INTERVAL '30 days',
        CURRENT_DATE,
        '1 day'
    )::DATE AS report_date
) dates
LEFT JOIN admissions a      ON DATE(a.admission_date) = dates.report_date
LEFT JOIN (
    SELECT DATE(snapshot_date) AS snap_date,
           ROUND(AVG(CASE WHEN status='occupied' THEN 1.0 ELSE 0 END) * 100, 1)
           AS bed_occupancy_rate_pct
    FROM facility_resources
    GROUP BY snap_date
) occ ON occ.snap_date = dates.report_date
LEFT JOIN staff_scheduling s ON DATE(s.shift_start) = dates.report_date
GROUP BY dates.report_date
ORDER BY dates.report_date;
