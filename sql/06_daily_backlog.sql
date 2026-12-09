-- Table: daily_backlog. Holds: fault tickets still open at the end of each day.
-- Grain: one row per calendar day.
-- A ticket is open on a day if it was created on or before that day
-- and is not closed by the end of that day.
CREATE OR REPLACE TABLE daily_backlog AS
SELECT c.day,
       count(f.ticket_id) AS open_at_end_of_day
FROM dim_calendar c
LEFT JOIN fact_tickets f
  ON f.is_fault
 AND CAST(f.created_at AS DATE) <= c.day
 AND (f.closed_at IS NULL OR CAST(f.closed_at AS DATE) > c.day)
GROUP BY c.day
ORDER BY c.day;
