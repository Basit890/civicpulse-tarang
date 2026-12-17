-- Provisional first-time resolution classification.
-- BRD R16.
-- Requires 00_canonical_faults.sql.
-- closed_at is used as the resolution timestamp proxy.
-- Follow-up window: seven days after closure.
-- Complaint data coverage ends on 31 October 2026.
-- Incomplete follow-up periods are excluded.
-- Issue_standard is the provisional issue group.

CREATE OR REPLACE TEMP VIEW ftr_ticket_analysis AS

WITH eligible_resolutions AS (
    SELECT
        ticket_id,
        TRIM(cust_hash) AS cust_hash,
        area_name,
        issue_standard,
        created_at,
        closed_at
    FROM canonical_fault_tickets
    WHERE state IN ('CLOSED', 'RESOLVED')
      AND closed_at IS NOT NULL
      AND closed_at >= created_at
      AND cust_hash IS NOT NULL
      AND TRIM(cust_hash) <> ''
      AND closed_at + INTERVAL '7 days'
          < TIMESTAMP '2026-11-01 00:00:00'
)

SELECT
    r.*,
    CASE
        WHEN EXISTS (
            SELECT 1
            FROM canonical_fault_tickets n
            WHERE TRIM(n.cust_hash) = r.cust_hash
              AND n.issue_standard = r.issue_standard
              AND n.ticket_id <> r.ticket_id
              AND n.created_at > r.closed_at
              AND n.created_at <=
                  r.closed_at + INTERVAL '7 days'
        )
        THEN 0
        ELSE 1
    END AS is_ftr
FROM eligible_resolutions r;
