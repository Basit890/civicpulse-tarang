-- First-time resolution by issue type.

SELECT
    issue_standard,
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
GROUP BY issue_standard
ORDER BY ftr_pct ASC, issue_standard;
