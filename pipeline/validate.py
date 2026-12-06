
from datetime import datetime
from pathlib import Path
import pandas as pd
import duckdb
try:
    from .rejects import create_rejects_table, insert_reject
except ImportError:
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


DB = Path("data/warehouse.duckdb")
TARGETS = Path("data/raw/TB_tickets_targets.csv")


def read_known_issues():
    targets = pd.read_csv(TARGETS, dtype=str, keep_default_na=False)
    return set(targets["ISSUE"].str.strip().str.upper()) - {""}


def validate_database(con, known_issues):
    """Rebuild validation outputs within the caller's transaction."""
    cur = con.execute("""
        SELECT * FROM raw_tickets ORDER BY load_month, source_row
    """)
    names = [d[0] for d in cur.description]
    rows = [dict(zip(names, values)) for values in cur.fetchall()]
    con.execute("DROP TABLE IF EXISTS rejects")
    con.execute("DROP TABLE IF EXISTS loaded")
    create_rejects_table(con)
    con.execute("""
        CREATE TABLE loaded (
            TICKET_ID VARCHAR, CREATED VARCHAR, CLOSED VARCHAR,
            ISSUE VARCHAR, ISSUE_STANDARD VARCHAR, AREA VARCHAR,
            STATE VARCHAR, VIA VARCHAR, CUST_HASH VARCHAR, PLAN VARCHAR,
            source_file VARCHAR, source_row BIGINT, load_month VARCHAR
        )
    """)
    accepted, rejected, seen = [], [], set()
    for row in rows:
        reason = validate_row(row, known_issues)
        if reason is None:
            key = row["record_fingerprint"]
            if key in seen:
                reason = "DUPLICATE_RECORD"
            else:
                seen.add(key)
        if reason is None:
            issue = row["ISSUE"].strip().upper()
            accepted.append([
                row["TICKET_ID"], row["CREATED"], row["CLOSED"],
                row["ISSUE"], ISSUE_MAPPING.get(issue, issue), get_area(row),
                row["STATE"], row["VIA"], row["CUST_HASH"], row["PLAN"],
                row["source_file"], row["source_row"], row["load_month"]
            ])
        else:
            rejected.append([row["TICKET_ID"], reason, row["source_file"],
                             row["source_row"], row["CREATED"]])
    if accepted:
        con.executemany("INSERT INTO loaded VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", accepted)
    if rejected:
        con.executemany("INSERT INTO rejects VALUES (?, ?, ?, ?, ?)", rejected)
    counts = con.execute("""
        SELECT r.source_file, count(*) AS raw_count,
               count(l.source_row) AS loaded_count,
               count(j.source_row) AS rejected_count
        FROM raw_tickets r
        LEFT JOIN loaded l USING (source_file, source_row)
        LEFT JOIN rejects j USING (source_file, source_row)
        GROUP BY r.source_file
    """).fetchall()
    if any(raw != valid + bad for _, raw, valid, bad in counts):
        raise ValueError("Row reconciliation failed")
    if len(rows) != len(accepted) + len(rejected):
        raise ValueError("Overall reconciliation failed")
    return {file: (raw, valid, bad) for file, raw, valid, bad in counts}


def main():
    if not DB.exists():
        raise FileNotFoundError("Run the updated loader first")
    with duckdb.connect(str(DB)) as con:
        con.execute("BEGIN")
        counts = validate_database(con, read_known_issues())
        con.execute("COMMIT")
    for file, (raw, valid, bad) in counts.items():
        print(f"{file}: read={raw} loaded={valid} set_aside={bad}")


if __name__ == "__main__":
    main()
