-- One row per area (22). area_key is a stable number for joins.
CREATE OR REPLACE TABLE dim_area AS
SELECT row_number() OVER (ORDER BY area_name) AS area_key,
       area_name
FROM (SELECT DISTINCT area_name FROM fact_tickets);
