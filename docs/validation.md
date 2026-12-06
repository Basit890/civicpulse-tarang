
# Data Validation and Rejected Records

## 1. Purpose

This module validates incoming ticket records and
separates valid records from rejected records.

Every rejected record is assigned a reason code,
source filename and source row number.

Original raw files remain unchanged.

## 2. Validation Rules

| Reason Code | Description |
|---|---|
| MISSING_TICKET_ID | Ticket ID is missing |
| MISSING_CREATED | Creation date is missing |
| INVALID_CREATED_DATE | Creation date cannot be parsed |
| INVALID_CLOSED_DATE | Closure date cannot be parsed |
| INVALID_CHRONOLOGY | Closure occurs before creation |
| MISSING_STATUS | Ticket status is missing |
| INVALID_STATUS | Ticket status is not recognised |
| MISSING_CLOSED_DATE | Closed ticket has no closure date |
| MISSING_ISSUE | Issue category is missing |
| UNKNOWN_ISSUE | Issue category is not recognised |
| DUPLICATE_RECORD | Additional exact copy of a record |
| TEST_RECORD | Record is marked as TEST |

The reason codes are provisional until aligned
with the approved project Design Document.

## 3. Date Handling

The validation module supports multiple date
formats, including:

- Day-Month-Year
- Day/Month/Year
- ISO datetime
- Two-digit years
- AM/PM time formats

Original timestamps are preserved.

Records with closure timestamps earlier than
creation timestamps are set aside.

## 4. Issue Category Handling

Standard issue categories are retrieved from
the SLA targets file.

Historical issue categories are mapped to
standard categories through a mapping dictionary.

Both original and standardised issue values
are retained in the processed data.

The historical mappings are provisional
implementation assumptions.

## 5. Missing Area Handling

Records with missing service areas are retained.

Their reporting area is assigned to Unallocated
without modifying the original raw file.

## 6. Duplicate Handling

Exact duplicates are identified by comparing
all original field values.

The first valid occurrence is retained.
Additional identical copies are set aside.

The one-hour cross-channel duplicate complaint
rule is outside the current implementation.

## 7. Database Tables

### loaded

Contains records that pass validation, with CUST_HASH (SHA-256 from the loader) instead of CUST_ID.

### rejects

Contains rejected records with:

- ticket_id
- reason_code
- source_file
- source_row
- created_raw

## 8. Row Reconciliation

The following condition must always hold:

Raw records = Loaded records + Rejected records

The validation module checks reconciliation
for each source file and the overall dataset.

## 9. Data Protection

- Raw data is never modified.
- Customer names and phone numbers remain in raw data.
- Client datasets are excluded from version control.
- Generated database files are excluded from Git.
- Automated tests use synthetic records.

## 10. Running Validation

The loader and validator share `data/warehouse.duckdb`. The loader preserves every raw record, source filename and one-based source record number. A SHA-256 fingerprint of the original record supports exact duplicate detection without retaining names or phone numbers. The loader invokes validation in the same transaction and records actual loaded and rejected counts in run_log. Historical log entries describe the run at the time it occurred.
 
Existing databases created by the old loader lack source provenance. Back up the old database and rebuild with the updated loader; do not delete the original files.

Run from the project root:

    python pipeline/load.py all

To revalidate the existing raw_tickets snapshot:

    python pipeline/validate.py

## 11. Database Verification

    python pipeline/verify_database.py

The verification checks record counts,
rejection information and database accessibility.

## 12. Automated Tests

    python -m pytest tests/test_validation.py -v

Tests cover date validation, issue mapping,
duplicate detection, missing areas, rejected
record insertion and row reconciliation.

## 13. Remaining Integration

- Align reason codes with the approved Design Document.
- Confirm provisional business-rule assumptions.
- Parquet integration remains pending.

