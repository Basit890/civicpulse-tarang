-- Table: daily_tickets. Holds: fault tickets opened and closed per day.
-- Grain: one row per day, area and fault type.
-- One row per day, area and fault type: how many tickets opened and closed.
CREATE OR REPLACE TABLE daily_tickets AS
WITH opened AS (
    SELECT CAST(created_at AS DATE) AS day, area_name, issue_standard,
           count(*) AS tickets_opened
    FROM fact_tickets WHERE is_fault GROUP BY ALL
), closed AS (
    SELECT CAST(closed_at AS DATE) AS day, area_name, issue_standard,
           count(*) AS tickets_closed
    FROM fact_tickets WHERE closed_at IS NOT NULL AND is_fault GROUP BY ALL
)
SELECT coalesce(o.day, c.day) AS day,
       coalesce(o.area_name, c.area_name) AS area_name,
       coalesce(o.issue_standard, c.issue_standard) AS issue_standard,
       coalesce(o.tickets_opened, 0) AS tickets_opened,
       coalesce(c.tickets_closed, 0) AS tickets_closed
FROM opened o
FULL OUTER JOIN closed c
  ON o.day = c.day AND o.area_name = c.area_name AND o.issue_standard = c.issue_standard;
