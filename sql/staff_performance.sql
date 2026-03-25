-- ============================================================
-- staff_performance.sql
-- Staffing KPIs, shift coverage, and department ratio analysis.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Staff-to-patient ratio by department and shift
-- -----------------------------------------------------------
SELECT
    s.department,
    DATE(s.shift_start)                     AS shift_date,
    s.shift_type,
    COUNT(DISTINCT s.employee_id)           AS staff_on_shift,
    COUNT(DISTINCT a.patient_id)            AS patients_during_shift,
    ROUND(
        COUNT(DISTINCT s.employee_id) * 1.0
        / NULLIF(COUNT(DISTINCT a.patient_id), 0)
    , 3)                                    AS staff_to_patient_ratio,
    CASE
        WHEN COUNT(DISTINCT s.employee_id) * 1.0
             / NULLIF(COUNT(DISTINCT a.patient_id), 0) < 0.20 THEN 'Understaffed'
        WHEN COUNT(DISTINCT s.employee_id) * 1.0
             / NULLIF(COUNT(DISTINCT a.patient_id), 0) < 0.33 THEN 'Adequate'
        ELSE 'Well Staffed'
    END                                     AS staffing_status
FROM staff_scheduling s
LEFT JOIN admissions a
    ON  s.department = a.department
    AND a.admission_date BETWEEN s.shift_start AND s.shift_end
WHERE s.shift_start >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY s.department, shift_date, s.shift_type
ORDER BY staff_to_patient_ratio ASC;


-- -----------------------------------------------------------
-- 2. Overtime and coverage gaps
-- -----------------------------------------------------------
SELECT
    s.department,
    COUNT(DISTINCT s.employee_id)           AS total_staff,
    SUM(CASE WHEN s.overtime_hours > 0 THEN 1 ELSE 0 END)
                                            AS staff_with_overtime,
    ROUND(AVG(s.overtime_hours), 1)         AS avg_overtime_hours,
    SUM(CASE WHEN s.shift_filled = FALSE THEN 1 ELSE 0 END)
                                            AS unfilled_shifts,
    ROUND(
        SUM(CASE WHEN s.shift_filled = FALSE THEN 1 ELSE 0 END)
        * 100.0 / NULLIF(COUNT(*), 0)
    , 1)                                    AS unfilled_shift_pct
FROM staff_scheduling s
WHERE DATE(s.shift_start) >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY s.department
ORDER BY unfilled_shift_pct DESC;


-- -----------------------------------------------------------
-- 3. Shift type analysis (day / evening / night)
-- -----------------------------------------------------------
SELECT
    shift_type,
    department,
    COUNT(*)                                AS total_shifts,
    ROUND(AVG(staff_count), 1)              AS avg_staff_per_shift,
    MIN(staff_count)                        AS min_staff_shift,
    SUM(CASE WHEN staff_count < min_required_staff
             THEN 1 ELSE 0 END)             AS understaffed_shifts
FROM staff_scheduling
WHERE shift_start >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY shift_type, department
ORDER BY understaffed_shifts DESC;
