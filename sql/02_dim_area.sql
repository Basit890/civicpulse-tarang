-- Table: dim_area. Holds: the list of service areas.
-- Grain: one row per area.
-- One row per area (22). area_key is a stable number for joins.
CREATE OR REPLACE TABLE dim_area AS
SELECT hash(area_name) AS area_key,
       area_name
FROM (SELECT DISTINCT area_name FROM fact_tickets);
