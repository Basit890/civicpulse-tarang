
import sys
from pathlib import Path
import duckdb


# Allow imports from the pipeline folder
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "pipeline")
)


from validate import (
    validate_row,
    parse_date,
    get_area,
    is_duplicate
)

from rejects import (
    create_rejects_table,
    insert_reject
)


# Standard issue categories for testing
KNOWN_ISSUES = {
    "NO INTERNET",
    "LINK DOWN",
    "ONT FAULT",
    "FREQUENT DISCONNECTION",
    "SLOW SPEED",
    "WIFI ISSUE"
}


# Create a valid synthetic record
def make_valid_record():

    return {
        "TICKET_ID": "TEST001",
        "CREATED": "01-11-2025 10:00",
        "CLOSED": "02-11-2025 12:00",
        "STATE": "CLOSED",
        "ISSUE": "NO INTERNET",
        "AREA": "Area A"
    }


# Test 1: Valid record
def test_valid_record():

    row = make_valid_record()

    assert validate_row(row, KNOWN_ISSUES) is None


# Test 2: Missing ticket ID
def test_missing_ticket_id():

    row = make_valid_record()
    row["TICKET_ID"] = ""

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "MISSING_TICKET_ID"


# Test 3: Missing creation date
def test_missing_created():

    row = make_valid_record()
    row["CREATED"] = ""

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "MISSING_CREATED"


# Test 4: Invalid creation date
def test_invalid_created_date():

    row = make_valid_record()
    row["CREATED"] = "35-11-2025 10:00"

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "INVALID_CREATED_DATE"


# Test 5: Invalid closure date
def test_invalid_closed_date():

    row = make_valid_record()
    row["CLOSED"] = "99-11-2025 10:00"

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "INVALID_CLOSED_DATE"


# Test 6: Invalid chronology
def test_invalid_chronology():

    row = make_valid_record()
    row["CLOSED"] = "31-10-2025 10:00"

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "INVALID_CHRONOLOGY"


# Test 7: Invalid status
def test_invalid_status():

    row = make_valid_record()
    row["STATE"] = "UNKNOWN"

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "INVALID_STATUS"


# Test 8: Missing closure date
def test_missing_closed_date():

    row = make_valid_record()
    row["CLOSED"] = ""

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "MISSING_CLOSED_DATE"


# Test 9: Unknown issue
def test_unknown_issue():

    row = make_valid_record()
    row["ISSUE"] = "ABC PROBLEM"

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "UNKNOWN_ISSUE"


# Test 10: Historical issue mapping
def test_issue_mapping():

    row = make_valid_record()
    row["ISSUE"] = "INTERNET DOWN"

    assert validate_row(
        row, KNOWN_ISSUES
    ) is None


# Test 11: TEST record
def test_test_record():

    row = make_valid_record()
    row["ISSUE"] = "TEST"

    assert validate_row(
        row, KNOWN_ISSUES
    ) == "TEST_RECORD"


# Test 12: Missing area
def test_missing_area():

    row = make_valid_record()
    row["AREA"] = ""

    assert get_area(row) == "Unallocated"

    # Ensure original value remains unchanged
    assert row["AREA"] == ""


# Test 13: Exact duplicate
def test_duplicate_record():

    row = make_valid_record()

    seen_records = set()

    assert is_duplicate(row, seen_records) is False

    assert is_duplicate(
        row.copy(), seen_records
    ) is True


# Test 14: Additional date format
def test_am_pm_date_format():

    result = parse_date("22/10/26 06:25 PM")

    assert result is not None
    assert result.year == 2026
    assert result.hour == 18
    assert result.minute == 25


# Test 15: Open ticket without closure date
def test_open_ticket():

    row = make_valid_record()
    row["STATE"] = "OPEN"
    row["CLOSED"] = ""

    assert validate_row(
        row, KNOWN_ISSUES
    ) is None


# Test 16: Insert and query a rejected record
def test_rejects_table():

    con = duckdb.connect(":memory:")

    try:

        create_rejects_table(con)

        row = make_valid_record()
        row["CREATED"] = ""

        reason = validate_row(
            row, KNOWN_ISSUES
        )

        assert reason == "MISSING_CREATED"

        insert_reject(
            con,
            row,
            reason,
            "synthetic_test.csv",
            1
        )

        result = con.execute("""
            SELECT reason_code, source_file, source_row
            FROM rejects
            WHERE ticket_id = 'TEST001'
        """).fetchone()

        assert result == (
            "MISSING_CREATED",
            "synthetic_test.csv",
            1
        )

    finally:

        con.close()


# Test 17: Row reconciliation
def test_row_reconciliation():

    valid_row = make_valid_record()

    invalid_row = make_valid_record()
    invalid_row["CREATED"] = ""

    records = [valid_row, invalid_row]

    con = duckdb.connect(":memory:")

    try:

        create_rejects_table(con)

        valid_records = []

        for source_row, row in enumerate(
            records, start=1
        ):

            reason = validate_row(
                row, KNOWN_ISSUES
            )

            if reason is None:

                valid_records.append(row)

            else:

                insert_reject(
                    con,
                    row,
                    reason,
                    "synthetic_test.csv",
                    source_row
                )

        rejected_count = con.execute("""
            SELECT COUNT(*) FROM rejects
        """).fetchone()[0]

        assert len(valid_records) == 1
        assert rejected_count == 1

        assert len(records) == (
            len(valid_records) + rejected_count
        )

    finally:

        con.close()

