-- Provisional savings scenario for the client's question.
-- Rank areas by repeat complaint count.
-- Exclude Unallocated from the candidate areas.
-- Use the overall weighted repeat rate as the benchmark.
-- Avoidable repeat tickets are not verified technician visits.

WITH area_stats AS (
    SELECT
        area_name,
        COUNT(*) AS eligible_tickets,
        CAST(SUM(is_repeat) AS BIGINT) AS repeat_tickets,
        AVG(CAST(is_repeat AS DOUBLE)) AS repeat_rate
    FROM repeat_ticket_analysis
    GROUP BY area_name
),
overall_benchmark AS (
    SELECT
        AVG(CAST(is_repeat AS DOUBLE)) AS target_rate
    FROM repeat_ticket_analysis
),
worst_five AS (
    SELECT *
    FROM area_stats
    WHERE area_name <> 'Unallocated'
    ORDER BY repeat_tickets DESC, area_name
    LIMIT 5
),
scenario AS (
    SELECT
        w.area_name,
        w.eligible_tickets,
        w.repeat_tickets,
        w.repeat_rate,
        b.target_rate,
        w.eligible_tickets * b.target_rate
            AS expected_repeats,
        GREATEST(
            0,
            w.repeat_tickets
            - w.eligible_tickets * b.target_rate
        ) AS avoidable_repeats
    FROM worst_five w
    CROSS JOIN overall_benchmark b
)
SELECT
    area_name,
    eligible_tickets,
    repeat_tickets,
    ROUND(repeat_rate * 100, 2)
        AS repeat_rate_pct,
    ROUND(target_rate * 100, 2)
        AS target_rate_pct,
    ROUND(expected_repeats, 2)
        AS expected_repeats,
    ROUND(avoidable_repeats, 2)
        AS annual_avoidable_repeats,
    ROUND(avoidable_repeats / 12.0, 2)
        AS monthly_avoidable_repeats
FROM scenario
ORDER BY repeat_tickets DESC, area_name;
