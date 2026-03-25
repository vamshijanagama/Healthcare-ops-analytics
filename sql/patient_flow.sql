-- ============================================================
-- patient_flow.sql
-- Tracks patient admissions, discharges, transfers, and
-- throughput metrics for the operational dashboard.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Daily admissions and discharges by department
-- -----------------------------------------------------------
SELECT
    DATE(admission_date)                    AS report_date,
    department,
    COUNT(DISTINCT patient_id)              AS total_admissions,
    COUNT(DISTINCT CASE WHEN DATE(discharge_date) = DATE(admission_date)
                        THEN patient_id END) AS same_day_discharges,
    ROUND(AVG(
        EXTRACT(EPOCH FROM (discharge_date - admission_date)) / 3600
    ), 2)                                   AS avg_los_hours,
    ROUND(AVG(
        EXTRACT(EPOCH FROM (discharge_date - admission_date)) / 86400
    ), 2)                                   AS avg_los_days
FROM admissions
WHERE discharge_date IS NOT NULL
  AND admission_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY report_date, department
ORDER BY report_date DESC, total_admissions DESC;


-- -----------------------------------------------------------
-- 2. Patient throughput — hourly volume by department
-- -----------------------------------------------------------
SELECT
    EXTRACT(HOUR FROM admission_date)       AS admission_hour,
    TO_CHAR(admission_date, 'Day')          AS day_of_week,
    department,
    COUNT(*)                                AS patient_volume
FROM admissions
WHERE admission_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY admission_hour, day_of_week, department
ORDER BY patient_volume DESC;


-- -----------------------------------------------------------
-- 3. Transfer activity (inter-department patient movement)
-- -----------------------------------------------------------
SELECT
    t.patient_id,
    t.from_department,
    t.to_department,
    t.transfer_timestamp,
    EXTRACT(EPOCH FROM (t.transfer_timestamp - a.admission_date)) / 60
                                            AS minutes_to_transfer,
    a.admission_type
FROM patient_transfers t
JOIN admissions a ON t.patient_id = a.patient_id
WHERE t.transfer_timestamp >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY t.transfer_timestamp DESC;


-- -----------------------------------------------------------
-- 4. Discharge bottleneck analysis
-- -----------------------------------------------------------
SELECT
    department,
    COUNT(*)                                AS pending_discharges,
    ROUND(AVG(
        EXTRACT(EPOCH FROM (NOW() - discharge_order_time)) / 60
    ), 0)                                   AS avg_wait_since_order_min,
    SUM(CASE WHEN EXTRACT(EPOCH FROM (NOW() - discharge_order_time)) / 60 > 120
             THEN 1 ELSE 0 END)             AS delayed_over_2hrs
FROM admissions
WHERE discharge_order_time IS NOT NULL
  AND actual_discharge_time IS NULL     -- still waiting to be discharged
GROUP BY department
ORDER BY avg_wait_since_order_min DESC;


-- -----------------------------------------------------------
-- 5. Readmission rate (30-day)
-- -----------------------------------------------------------
SELECT
    a1.department,
    COUNT(DISTINCT a1.patient_id)           AS total_discharged,
    COUNT(DISTINCT a2.patient_id)           AS readmitted_within_30d,
    ROUND(
        COUNT(DISTINCT a2.patient_id) * 100.0
        / NULLIF(COUNT(DISTINCT a1.patient_id), 0)
    , 1)                                    AS readmission_rate_pct
FROM admissions a1
LEFT JOIN admissions a2
    ON  a1.patient_id = a2.patient_id
    AND a2.admission_date BETWEEN a1.discharge_date
                              AND a1.discharge_date + INTERVAL '30 days'
    AND a2.admission_id <> a1.admission_id
WHERE a1.discharge_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY a1.department
ORDER BY readmission_rate_pct DESC;
