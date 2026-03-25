-- ============================================================
-- resource_utilization.sql
-- Bed occupancy, equipment usage, and room turnover metrics
-- powering the Resource Utilization Tableau dashboard.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Real-time bed occupancy by ward
-- -----------------------------------------------------------
SELECT
    ward,
    COUNT(bed_id)                           AS total_beds,
    SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END)
                                            AS occupied_beds,
    SUM(CASE WHEN status = 'available' THEN 1 ELSE 0 END)
                                            AS available_beds,
    SUM(CASE WHEN status = 'cleaning' THEN 1 ELSE 0 END)
                                            AS beds_in_turnover,
    ROUND(
        SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END)
        * 100.0 / NULLIF(COUNT(bed_id), 0)
    , 1)                                    AS occupancy_rate_pct,
    CASE
        WHEN SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END)
             * 100.0 / NULLIF(COUNT(bed_id), 0) > 90 THEN 'Critical'
        WHEN SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END)
             * 100.0 / NULLIF(COUNT(bed_id), 0) > 75 THEN 'High'
        ELSE 'Normal'
    END                                     AS capacity_status
FROM facility_resources
WHERE snapshot_date = CURRENT_DATE
GROUP BY ward
ORDER BY occupancy_rate_pct DESC;


-- -----------------------------------------------------------
-- 2. Equipment utilization rates
-- -----------------------------------------------------------
SELECT
    equipment_type,
    COUNT(equipment_id)                     AS total_units,
    ROUND(AVG(equipment_utilization_pct), 1) AS avg_utilization_pct,
    SUM(CASE WHEN equipment_utilization_pct >= 90 THEN 1 ELSE 0 END)
                                            AS units_near_capacity,
    SUM(CASE WHEN equipment_status = 'maintenance' THEN 1 ELSE 0 END)
                                            AS units_in_maintenance,
    MIN(equipment_utilization_pct)          AS min_utilization,
    MAX(equipment_utilization_pct)          AS max_utilization
FROM facility_resources
WHERE equipment_id IS NOT NULL
  AND snapshot_date = CURRENT_DATE
GROUP BY equipment_type
ORDER BY avg_utilization_pct DESC;


-- -----------------------------------------------------------
-- 3. Room turnover time trend (last 30 days)
-- -----------------------------------------------------------
SELECT
    DATE(discharge_time)                    AS turnover_date,
    ward,
    COUNT(*)                                AS rooms_turned,
    ROUND(AVG(room_turnover_minutes), 1)    AS avg_turnover_min,
    ROUND(MIN(room_turnover_minutes), 1)    AS min_turnover_min,
    ROUND(MAX(room_turnover_minutes), 1)    AS max_turnover_min,
    SUM(CASE WHEN room_turnover_minutes > 60 THEN 1 ELSE 0 END)
                                            AS delayed_turnovers
FROM room_turnover_log
WHERE discharge_time >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY turnover_date, ward
ORDER BY turnover_date DESC;


-- -----------------------------------------------------------
-- 4. Capacity forecast — beds needed next 24 hours
-- -----------------------------------------------------------
WITH recent_patterns AS (
    SELECT
        EXTRACT(HOUR FROM admission_date)   AS hour_of_day,
        TO_CHAR(admission_date, 'Day')      AS day_of_week,
        department,
        AVG(daily_census)                   AS avg_census
    FROM (
        SELECT
            DATE(admission_date)            AS admission_day,
            EXTRACT(HOUR FROM admission_date) AS admission_date,
            TO_CHAR(admission_date, 'Day')  AS day_of_week,
            department,
            COUNT(*)                        AS daily_census
        FROM admissions
        WHERE admission_date >= CURRENT_DATE - INTERVAL '8 weeks'
        GROUP BY 1, 2, 3, 4
    ) sub
    GROUP BY hour_of_day, day_of_week, department
)
SELECT
    department,
    ROUND(SUM(avg_census), 0)               AS projected_admissions_24h,
    ROUND(SUM(avg_census) * 1.15, 0)        AS projected_with_buffer
FROM recent_patterns
WHERE day_of_week = TO_CHAR(CURRENT_DATE + 1, 'Day')
GROUP BY department
ORDER BY projected_admissions_24h DESC;
