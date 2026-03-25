-- ============================================================
-- wait_time_metrics.sql
-- Patient wait time queries at each care stage.
-- Powers the Tableau drill-down wait time dashboard.
-- ============================================================

-- -----------------------------------------------------------
-- 1. End-to-end wait time by department and stage
-- -----------------------------------------------------------
SELECT
    department,
    ROUND(AVG(EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60), 1)
                                            AS avg_triage_wait_min,
    ROUND(AVG(EXTRACT(EPOCH FROM (physician_assign_time - triage_time)) / 60), 1)
                                            AS avg_physician_wait_min,
    ROUND(AVG(EXTRACT(EPOCH FROM (bed_assign_time - physician_assign_time)) / 60), 1)
                                            AS avg_bed_wait_min,
    ROUND(AVG(EXTRACT(EPOCH FROM (lab_result_time - lab_order_time)) / 60), 1)
                                            AS avg_lab_wait_min,
    ROUND(AVG(EXTRACT(EPOCH FROM (actual_discharge_time - discharge_order_time)) / 60), 1)
                                            AS avg_discharge_wait_min,
    -- Total door-to-discharge
    ROUND(AVG(EXTRACT(EPOCH FROM (actual_discharge_time - arrival_time)) / 60), 1)
                                            AS avg_total_visit_min,
    COUNT(*)                                AS patient_volume
FROM admissions
WHERE arrival_time >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY department
ORDER BY avg_total_visit_min DESC;


-- -----------------------------------------------------------
-- 2. Wait time by hour of day (peak demand identification)
-- -----------------------------------------------------------
SELECT
    EXTRACT(HOUR FROM arrival_time)         AS arrival_hour,
    department,
    COUNT(*)                                AS patient_volume,
    ROUND(AVG(EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60), 1)
                                            AS avg_triage_wait_min,
    ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP (
        ORDER BY EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60
    ), 1)                                   AS p90_triage_wait_min
FROM admissions
WHERE arrival_time >= CURRENT_DATE - INTERVAL '30 days'
  AND triage_time IS NOT NULL
GROUP BY arrival_hour, department
ORDER BY avg_triage_wait_min DESC;


-- -----------------------------------------------------------
-- 3. SLA compliance — patients seen within target times
-- -----------------------------------------------------------
SELECT
    department,
    COUNT(*)                                AS total_patients,
    -- Target: triage within 10 min
    SUM(CASE WHEN EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60 <= 10
             THEN 1 ELSE 0 END)             AS triage_within_target,
    ROUND(
        SUM(CASE WHEN EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60 <= 10
                 THEN 1 ELSE 0 END)
        * 100.0 / NULLIF(COUNT(*), 0)
    , 1)                                    AS triage_sla_pct,
    -- Target: physician within 30 min
    SUM(CASE WHEN EXTRACT(EPOCH FROM (physician_assign_time - triage_time)) / 60 <= 30
             THEN 1 ELSE 0 END)             AS physician_within_target,
    ROUND(
        SUM(CASE WHEN EXTRACT(EPOCH FROM (physician_assign_time - triage_time)) / 60 <= 30
                 THEN 1 ELSE 0 END)
        * 100.0 / NULLIF(COUNT(*), 0)
    , 1)                                    AS physician_sla_pct
FROM admissions
WHERE arrival_time >= CURRENT_DATE - INTERVAL '30 days'
  AND triage_time IS NOT NULL
  AND physician_assign_time IS NOT NULL
GROUP BY department
ORDER BY triage_sla_pct ASC;


-- -----------------------------------------------------------
-- 4. Wait time trend — week over week
-- -----------------------------------------------------------
SELECT
    DATE_TRUNC('week', arrival_time)        AS week_start,
    department,
    ROUND(AVG(EXTRACT(EPOCH FROM (triage_time - arrival_time)) / 60), 1)
                                            AS avg_triage_wait_min,
    ROUND(AVG(EXTRACT(EPOCH FROM (actual_discharge_time - arrival_time)) / 60), 1)
                                            AS avg_total_visit_min,
    COUNT(*)                                AS weekly_volume
FROM admissions
WHERE arrival_time >= CURRENT_DATE - INTERVAL '12 weeks'
GROUP BY week_start, department
ORDER BY week_start DESC, department;
