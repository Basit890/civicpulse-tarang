-- Provisional canonical fault ticket view.
-- One record per ticket ID.
-- Original warehouse and raw records remain unchanged.
-- Permanent implementation requires team agreement.
-- Source file and row provide deterministic selection.
-- Channel attribution requires a separate business rule.

CREATE OR REPLACE TEMP VIEW canonical_fault_tickets AS

SELECT *
FROM fact_tickets
WHERE is_fault = TRUE

QUALIFY ROW_NUMBER() OVER (
    PARTITION BY ticket_id
    ORDER BY source_file, source_row
) = 1;
