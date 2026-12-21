-- First-time resolution by service area.
-- Requires 06_ftr_base.sql.

SELECT
    area_name,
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
GROUP BY area_name
ORDER BY ftr_pct ASC, area_name;
