-- Weekly Ticket Position.
-- Parameter: week-ending date (inclusive).
-- Requires 00_canonical_faults.sql.
-- Uses elapsed-hour SLA thresholds.
-- Unknown customer plans excluded from overdue assessment.
-- Closure timestamp used as resolution proxy.
-- Outage remarks pending NOC outage log.

WITH parameters AS (
    SELECT
        CAST(? AS DATE) AS week_end
),
boundaries AS (
    SELECT
        week_end - INTERVAL '6 days' AS week_start,
        week_end + INTERVAL '1 day' AS end_exclusive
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
weekly AS (
    SELECT
        t.area_name,

        COUNT(*) FILTER (
            WHERE t.created_at < b.week_start
              AND (
                  t.closed_at IS NULL
                  OR t.closed_at >= b.week_start
              )
        ) AS brought_forward,

        COUNT(*) FILTER (
            WHERE t.created_at >= b.week_start
              AND t.created_at < b.end_exclusive
        ) AS created,

        COUNT(*) FILTER (
            WHERE t.closed_at >= b.week_start
              AND t.closed_at < b.end_exclusive
        ) AS resolved,

        COUNT(*) FILTER (
            WHERE t.created_at < b.end_exclusive
              AND (
                  t.closed_at IS NULL
                  OR t.closed_at >= b.end_exclusive
              )
        ) AS pending,

        COUNT(*) FILTER (
            WHERE t.created_at < b.end_exclusive
              AND (
                  t.closed_at IS NULL
                  OR t.closed_at >= b.end_exclusive
              )
              AND t.allowed_hours IS NOT NULL
              AND EPOCH(
                  b.end_exclusive - t.created_at
              ) / 3600.0 > t.allowed_hours
        ) AS beyond_time,

        COUNT(*) FILTER (
            WHERE t.created_at < b.end_exclusive
              AND (
                  t.closed_at IS NULL
                  OR t.closed_at >= b.end_exclusive
              )
              AND t.allowed_hours IS NULL
        ) AS pending_unknown_sla

    FROM ticket_targets t
    CROSS JOIN boundaries b
    GROUP BY t.area_name
)

SELECT
    area_name,
    brought_forward,
    created,
    resolved,
    pending,
    beyond_time,
    pending_unknown_sla
FROM weekly
ORDER BY area_name;
