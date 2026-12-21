-- Monthly Service Report.
-- Parameter: any date within the reporting month.
-- BRD R22 and Business Rule 1.
-- Requires canonical fault, repeat and FTR views.
-- All reporting cohorts based on ticket creation month.
-- Percentages displayed to one decimal place.
-- Unknown SLA and customer identifiers excluded
-- from their respective measure denominators.

WITH parameters AS (
    SELECT
        DATE_TRUNC('month', CAST(? AS DATE))
            AS month_start
),
boundaries AS (
    SELECT
        month_start,
        month_start + INTERVAL '1 month'
            AS month_end
    FROM parameters
),
ticket_targets AS (
    SELECT
        f.*,
        CASE f.customer_type
            WHEN 'HOME'
                THEN d.home_hours_allowed
            WHEN 'BUSINESS'
                THEN d.business_hours_allowed
            ELSE NULL
        END AS allowed_hours
    FROM canonical_fault_tickets f
    LEFT JOIN dim_issue d
      ON f.issue_standard = d.issue_standard
),
ticket_counts AS (
    SELECT
        t.area_name,
        COUNT(*) AS tickets,

        COUNT(*) FILTER (
            WHERE t.closed_at IS NOT NULL
              AND t.hours_to_close IS NOT NULL
              AND t.allowed_hours IS NOT NULL
        ) AS sla_eligible,

        COUNT(*) FILTER (
            WHERE t.closed_at IS NOT NULL
              AND t.hours_to_close IS NOT NULL
              AND t.allowed_hours IS NOT NULL
              AND t.hours_to_close <= t.allowed_hours
        ) AS within_time

    FROM ticket_targets t
    CROSS JOIN boundaries b
    WHERE t.created_at >= b.month_start
      AND t.created_at < b.month_end
    GROUP BY t.area_name
),
repeat_counts AS (
    SELECT
        r.area_name,
        COUNT(*) AS repeat_eligible,
        SUM(r.is_repeat) AS repeat_tickets
    FROM repeat_ticket_analysis r
    CROSS JOIN boundaries b
    WHERE r.created_at >= b.month_start
      AND r.created_at < b.month_end
    GROUP BY r.area_name
),
ftr_counts AS (
    SELECT
        f.area_name,
        COUNT(*) AS ftr_eligible,
        SUM(f.is_ftr) AS successful_ftr
    FROM ftr_ticket_analysis f
    CROSS JOIN boundaries b
    WHERE f.created_at >= b.month_start
      AND f.created_at < b.month_end
    GROUP BY f.area_name
),
areas AS (
    SELECT DISTINCT area_name
    FROM canonical_fault_tickets
)

SELECT
    a.area_name,
    COALESCE(t.tickets, 0) AS tickets,

    ROUND(
        100.0 * t.within_time
        / NULLIF(t.sla_eligible, 0),
        1
    ) AS within_time_pct,

    CAST(
        COALESCE(r.repeat_tickets, 0)
        AS BIGINT
    ) AS repeat_tickets,

    ROUND(
        100.0 * r.repeat_tickets
        / NULLIF(r.repeat_eligible, 0),
        1
    ) AS repeat_rate_pct,

    ROUND(
        100.0 * f.successful_ftr
        / NULLIF(f.ftr_eligible, 0),
        1
    ) AS ftr_pct,

    COALESCE(t.sla_eligible, 0)
        AS sla_eligible,

    COALESCE(t.within_time, 0)
        AS within_time,

    COALESCE(r.repeat_eligible, 0)
        AS repeat_eligible,

    COALESCE(f.ftr_eligible, 0)
        AS ftr_eligible,

    COALESCE(f.successful_ftr, 0)
        AS successful_ftr

FROM areas a
LEFT JOIN ticket_counts t
    ON a.area_name = t.area_name
LEFT JOIN repeat_counts r
    ON a.area_name = r.area_name
LEFT JOIN ftr_counts f
    ON a.area_name = f.area_name

ORDER BY a.area_name;
