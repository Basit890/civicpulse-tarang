-- Table: dim_calendar. Holds: every date from the first to the last ticket.
-- Grain: one row per calendar day.
CREATE OR REPLACE TABLE dim_calendar AS
SELECT CAST(d AS DATE) AS day
FROM generate_series(
    (SELECT CAST(min(created_at) AS DATE) FROM fact_tickets),
    (SELECT CAST(max(created_at) AS DATE) FROM fact_tickets),
    INTERVAL 1 DAY) AS t(d);
