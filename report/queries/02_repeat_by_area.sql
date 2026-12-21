-- BRD R17: Repeat complaints by area.

SELECT
    area_name,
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
GROUP BY area_name
ORDER BY repeat_tickets DESC, area_name;
