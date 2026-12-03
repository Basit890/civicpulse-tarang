
from datetime import datetime
from pathlib import Path
import pandas as pd
import duckdb
from rejects import create_rejects_table, insert_reject


# Parse different date formats
def parse_date(value):

    formats = [
        "%d-%m-%Y %H:%M",
        "%d/%m/%Y %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%d/%m/%y %I:%M %p",
        "%d/%m/%Y %I:%M %p"
    ]

    for date_format in formats:
        try:
            return datetime.strptime(
                value.strip(), date_format
            )
        except ValueError:
            continue

    return None


# Map historical issue categories
ISSUE_MAPPING = {
    "INTERNET DOWN": "NO INTERNET",
    "NO CONNECTIVITY": "NO INTERNET",
    "LOW SPEED": "SLOW SPEED",
    "SPEED ISSUE": "SLOW SPEED",
    "LOS / LINK DOWN": "LINK DOWN"
}


# Validate issue categories
def validate_issue(row, known_issues):

    issue = (row.get("ISSUE") or "").strip().upper()

    if not issue:
        return "MISSING_ISSUE"

    if issue == "TEST":
        return "TEST_RECORD"

    if issue in ["BILLING", "INSTALLATION"]:
        return None

    standard_issue = ISSUE_MAPPING.get(issue, issue)

    if standard_issue not in known_issues:
        return "UNKNOWN_ISSUE"

    return None


# Handle missing areas
def get_area(row):

    area = (row.get("AREA") or "").strip()

    if not area:
        return "Unallocated"

    return area


# Detect exact duplicate records
def is_duplicate(row, seen_records):

    record_key = tuple(sorted(row.items()))

    if record_key in seen_records:
        return True

    seen_records.add(record_key)

    return False


# Validate individual records
def validate_row(row, known_issues):

    if not (row.get("TICKET_ID") or "").strip():
        return "MISSING_TICKET_ID"

    if not (row.get("CREATED") or "").strip():
        return "MISSING_CREATED"

    created = parse_date(row["CREATED"])

    if created is None:
        return "INVALID_CREATED_DATE"

    if (row.get("CLOSED") or "").strip():

        closed = parse_date(row["CLOSED"])

        if closed is None:
            return "INVALID_CLOSED_DATE"

        if closed < created:
            return "INVALID_CHRONOLOGY"

    status = (row.get("STATE") or "").strip().upper()

    if not status:
        return "MISSING_STATUS"

    valid_statuses = [
        "OPEN",
        "AWAITING CUSTOMER",
        "RESOLVED",
        "CLOSED"
    ]

    if status not in valid_statuses:
        return "INVALID_STATUS"

    if status == "CLOSED" and not (
        row.get("CLOSED") or ""
    ).strip():
        return "MISSING_CLOSED_DATE"

    return validate_issue(row, known_issues)


# Main program
def main():

    raw_folder = Path("data/raw")

    # Create processed data folder
    processed_folder = Path("data/processed")

    processed_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    database_path = (
        processed_folder / "civicpulse.duckdb"
    )

    # Read SLA targets
    targets = pd.read_csv(
        raw_folder / "TB_tickets_targets.csv",
        dtype=str,
        keep_default_na=False
    )

    known_issues = set(
        targets["ISSUE"].str.strip().str.upper()
    )

    known_issues.discard("")

    # Find monthly ticket files
    csv_files = sorted(
        raw_folder.glob("TB_tickets_????_??.csv")
    )

    if not csv_files:
        raise FileNotFoundError(
            "No monthly ticket files found"
        )

    # Connect to persistent DuckDB database
    con = duckdb.connect(str(database_path))

    try:

        # Start a database transaction
        con.execute("BEGIN TRANSACTION")

        # Reset our output tables for a fresh run
        con.execute("DROP TABLE IF EXISTS rejects")
        con.execute("DROP TABLE IF EXISTS loaded")

        create_rejects_table(con)

        valid_records = []
        seen_records = set()

        total_records = 0

        # Process each monthly file
        for file in csv_files:

            df = pd.read_csv(
                file,
                dtype=str,
                keep_default_na=False
            )

            records = df.to_dict("records")

            file_valid = 0
            file_rejected = 0

            total_records += len(records)

            # Validate every record
            for source_row, row in enumerate(
                records, start=1
            ):

                reason = validate_row(
                    row, known_issues
                )

                # Check exact duplicates
                if reason is None:

                    if is_duplicate(row, seen_records):
                        reason = "DUPLICATE_RECORD"

                if reason is None:

                    issue = row["ISSUE"].strip().upper()

                    # Select permitted columns only
                    loaded_row = {
                        "TICKET_ID": row.get("TICKET_ID", ""),
                        "CREATED": row.get("CREATED", ""),
                        "CLOSED": row.get("CLOSED", ""),
                        "ISSUE": row.get("ISSUE", ""),
                        "ISSUE_STANDARD": ISSUE_MAPPING.get(
                            issue, issue
                        ),
                        "AREA": get_area(row),
                        "STATE": row.get("STATE", ""),
                        "VIA": row.get("VIA", ""),
                        "CUST_ID": row.get("CUST_ID", ""),
                        "PLAN": row.get("PLAN", ""),
                        "source_file": file.name,
                        "source_row": source_row
                    }

                    valid_records.append(loaded_row)

                    file_valid += 1

                else:

                    insert_reject(
                        con,
                        row,
                        reason,
                        file.name,
                        source_row
                    )

                    file_rejected += 1

            # Check monthly reconciliation
            if len(records) != file_valid + file_rejected:
                raise ValueError(
                    f"Reconciliation failed: {file.name}"
                )

            print("\nFile:", file.name)
            print("Raw records:", len(records))
            print("Valid records:", file_valid)
            print("Rejected records:", file_rejected)
            print("Reconciliation: PASSED")

        # Convert valid records to DataFrame
        columns = [
            "TICKET_ID",
            "CREATED",
            "CLOSED",
            "ISSUE",
            "ISSUE_STANDARD",
            "AREA",
            "STATE",
            "VIA",
            "CUST_ID",
            "PLAN",
            "source_file",
            "source_row"
        ]

        valid_df = pd.DataFrame(
            valid_records,
            columns=columns
        )

        valid_df = valid_df.astype({
            column: "string"
            for column in columns
            if column != "source_row"
        })

        valid_df["source_row"] = (
            valid_df["source_row"].astype("int64")
        )

        # Register DataFrame with DuckDB
        con.register("valid_data", valid_df)

        # Create permanent loaded table
        con.execute("""
            CREATE TABLE loaded AS
            SELECT * FROM valid_data
        """)

        # Count records directly from database
        loaded_count = con.execute("""
            SELECT COUNT(*) FROM loaded
        """).fetchone()[0]

        rejected_count = con.execute("""
            SELECT COUNT(*) FROM rejects
        """).fetchone()[0]

        # Overall row reconciliation
        if total_records != loaded_count + rejected_count:
            raise ValueError(
                "Overall reconciliation failed"
            )

        # Save database changes
        con.execute("COMMIT")

        print("\n============================")
        print("OVERALL VALIDATION RESULTS")
        print("============================")

        print("Files processed:", len(csv_files))
        print("Total raw records:", total_records)
        print("Total loaded records:", loaded_count)
        print("Total rejected records:", rejected_count)

        # Summarise rejection reasons
        print("\nRejection summary:")

        print(con.execute("""
            SELECT reason_code, COUNT(*) AS total
            FROM rejects
            GROUP BY reason_code
            ORDER BY total DESC
        """).fetchdf())

        # Display standardised issue categories
        print("\nStandardised issue categories:")

        print(con.execute("""
            SELECT ISSUE_STANDARD, COUNT(*) AS total
            FROM loaded
            GROUP BY ISSUE_STANDARD
            ORDER BY total DESC
        """).fetchdf())

        print("\nOverall reconciliation: PASSED")

        print("\nDatabase saved at:", database_path)

    finally:

        # Close database connection
        con.close()


if __name__ == "__main__":
    main()
