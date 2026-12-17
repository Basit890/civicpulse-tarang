-- BRD R17: Monthly repeat complaint trends.

SELECT
    STRFTIME(created_at, '%Y-%m') AS reporting_month,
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
GROUP BY reporting_month
ORDER BY reporting_month;
