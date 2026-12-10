-- Table: daily_backlog. Holds: fault tickets still open at the end of each day.
-- Grain: one row per calendar day, area and fault type.
-- A ticket is open on a day if it was created on or before that day
-- and is not closed by the end of that day.
CREATE OR REPLACE TABLE daily_backlog AS
WITH combos AS (
    SELECT DISTINCT area_name, issue_standard
    FROM fact_tickets WHERE is_fault
)
SELECT c.day,
       k.area_name,
       k.issue_standard,
       count(f.ticket_id) AS open_at_end_of_day
FROM dim_calendar c
CROSS JOIN combos k
LEFT JOIN fact_tickets f
  ON f.is_fault
 AND f.area_name = k.area_name
 AND f.issue_standard = k.issue_standard
 AND CAST(f.created_at AS DATE) <= c.day
 AND (f.closed_at IS NULL OR CAST(f.closed_at AS DATE) > c.day)
GROUP BY c.day, k.area_name, k.issue_standard
ORDER BY c.day, k.area_name, k.issue_standard;
