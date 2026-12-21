-- Monthly first-time resolution.
-- BRD Business Rule 1: month of ticket creation.
-- Incomplete seven-day follow-up periods excluded.

SELECT
    STRFTIME(created_at, '%Y-%m')
        AS reporting_month,
    COUNT(*) AS eligible_resolutions,
    CAST(SUM(is_ftr) AS BIGINT)
        AS successful_ftr,
    CAST(COUNT(*) - SUM(is_ftr) AS BIGINT)
        AS unsuccessful_ftr,
    ROUND(
        100.0 * SUM(is_ftr)
        / NULLIF(COUNT(*), 0),
        2
    ) AS ftr_pct
FROM ftr_ticket_analysis
GROUP BY reporting_month
ORDER BY reporting_month;
