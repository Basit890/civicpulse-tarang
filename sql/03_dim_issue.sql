-- Table: dim_issue. Holds: fault types with the hours allowed for home and business.
-- Grain: one row per fault type.
-- One row per fault type, with the time allowed (from the client's targets file).
-- BILLING and INSTALLATION are not faults, so they have no limit.
CREATE OR REPLACE TABLE dim_issue AS
SELECT row_number() OVER (ORDER BY i.issue_standard) AS issue_key,
       i.issue_standard,
       t.HOME_HRS     AS home_hours_allowed,
       t.BUSINESS_HRS AS business_hours_allowed,
       t.ISSUE IS NOT NULL AS is_fault
FROM (SELECT DISTINCT issue_standard FROM fact_tickets) i
LEFT JOIN read_csv('data/raw/TB_tickets_targets.csv', all_varchar=false) t
       ON upper(trim(t.ISSUE)) = i.issue_standard;
