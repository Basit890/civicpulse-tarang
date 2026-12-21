-- BRD R17: Repeat complaints by issue type.

SELECT
    issue_standard,
    COUNT(*) AS eligible_tickets,
    CAST(SUM(is_repeat) AS BIGINT) AS repeat_tickets,
    ROUND(
        100.0 * SUM(is_repeat) / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_rate_pct,
    COUNT(DISTINCT CASE
        WHEN is_repeat = 1 THEN cust_hash
    END) AS customers_affected
FROM repeat_ticket_analysis
GROUP BY issue_standard
ORDER BY repeat_tickets DESC, issue_standard;
