-- Table: fact_tickets. Holds: every validated ticket with real timestamps and hours to close.
-- Grain: one row per ticket.
-- One row per validated ticket. Built from the "loaded" table.
-- Raw values are kept; standardised values go in new columns.
CREATE OR REPLACE TABLE fact_tickets AS
WITH parsed AS (
    SELECT *,
        coalesce(
            try_strptime(trim(CREATED), '%d-%m-%Y %H:%M'),
            try_strptime(trim(CREATED), '%d/%m/%y %I:%M %p'),
            try_strptime(trim(CREATED), '%Y-%m-%dT%H:%M:%S')
        ) AS created_at,
        coalesce(
            try_strptime(nullif(trim(CLOSED), ''), '%d-%m-%Y %H:%M'),
            try_strptime(nullif(trim(CLOSED), ''), '%d/%m/%y %I:%M %p'),
            try_strptime(nullif(trim(CLOSED), ''), '%Y-%m-%dT%H:%M:%S')
        ) AS closed_at
    FROM loaded
)
SELECT
    TICKET_ID                       AS ticket_id,
    created_at,
    closed_at,
    upper(trim(STATE))              AS state,
    coalesce((SELECT standard_area FROM area_alias WHERE raw_area = AREA), AREA) AS area_name,
    AREA                            AS area_raw,
    ISSUE_STANDARD                  AS issue_standard,
    ISSUE_STANDARD IN (SELECT upper(trim(ISSUE))
        FROM read_csv('data/raw/TB_tickets_targets.csv')) AS is_fault,
    VIA                             AS via,
    CUST_HASH                       AS cust_hash,
    PLAN                            AS plan_raw,
    CASE WHEN upper(trim(PLAN)) IN ('BIZ','BUSINESS') THEN 'BUSINESS'
         WHEN upper(trim(PLAN)) LIKE 'HOME%'          THEN 'HOME'
         ELSE 'UNKNOWN' END         AS customer_type,
    date_diff('minute', created_at, closed_at) / 60.0 AS hours_to_close,
    load_month, source_file, source_row
FROM parsed;
