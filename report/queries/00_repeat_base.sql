-- Central provisional repeat complaint classification.
-- BRD R10 and R15.
-- Uses canonical fault tickets to prevent duplicate counting.
-- Requires 00_canonical_faults.sql to be executed first.
-- Issue_standard is the provisional issue group.
-- Missing customer hashes excluded.
-- Historical coverage starts in November 2025.
-- Permanent warehouse deduplication pending team approval.

CREATE OR REPLACE TEMP VIEW repeat_ticket_analysis AS

WITH eligible_tickets AS (
    SELECT
        ticket_id,
        TRIM(cust_hash) AS cust_hash,
        area_name,
        issue_standard,
        created_at,
        closed_at,
        state
    FROM canonical_fault_tickets
    WHERE cust_hash IS NOT NULL
      AND TRIM(cust_hash) <> ''
),
linked_tickets AS (
    SELECT *,
        LAG(created_at) OVER (
            PARTITION BY cust_hash, issue_standard
            ORDER BY created_at, ticket_id
        ) AS previous_created_at
    FROM eligible_tickets
)
SELECT *,
    CASE
        WHEN previous_created_at IS NOT NULL
         AND created_at <= previous_created_at
             + INTERVAL '7 days'
        THEN 1
        ELSE 0
    END AS is_repeat
FROM linked_tickets;
