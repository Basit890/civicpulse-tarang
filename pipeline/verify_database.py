
import duckdb
from pathlib import Path
import pandas as pd


# Locate the database
database_path = Path(
    "data/processed/civicpulse.duckdb"
)

if not database_path.exists():
    raise FileNotFoundError("Database does not exist")


# Connect to the existing database
con = duckdb.connect(
    str(database_path),
    read_only=True
)


# Check available tables
print("\nAvailable tables:")

print(con.execute("""
    SHOW TABLES
""").fetchdf())


# Count loaded records
loaded_count = con.execute("""
    SELECT COUNT(*) FROM loaded
""").fetchone()[0]


# Count rejected records
rejected_count = con.execute("""
    SELECT COUNT(*) FROM rejects
""").fetchone()[0]


# Count original raw records
raw_folder = Path("data/raw")

csv_files = sorted(
    raw_folder.glob("TB_tickets_????_??.csv")
)

raw_count = 0

for file in csv_files:

    df = pd.read_csv(
        file,
        dtype=str,
        keep_default_na=False
    )

    raw_count += len(df)


# Display record counts
print("\nRecord reconciliation:")

print("Raw records:", raw_count)
print("Loaded records:", loaded_count)
print("Rejected records:", rejected_count)


# Check reconciliation
if raw_count != loaded_count + rejected_count:
    raise ValueError("Reconciliation failed")

print("Reconciliation: PASSED")


# Check rejection reasons
print("\nRejection summary:")

print(con.execute("""
    SELECT reason_code, COUNT(*) AS total
    FROM rejects
    GROUP BY reason_code
    ORDER BY total DESC
""").fetchdf())


# Check missing rejection information
missing_information = con.execute("""
    SELECT COUNT(*)
    FROM rejects
    WHERE reason_code IS NULL
       OR TRIM(reason_code) = ''
       OR source_file IS NULL
       OR TRIM(source_file) = ''
       OR source_row IS NULL
""").fetchone()[0]

if missing_information != 0:
    raise ValueError("Incomplete rejection information")

print("\nRejection information: PASSED")


# Query a known type of rejected record
print("\nExample of a rejected record:")

print(con.execute("""
    SELECT ticket_id,
           reason_code,
           source_file,
           source_row
    FROM rejects
    WHERE reason_code = 'INVALID_CHRONOLOGY'
    ORDER BY source_file, source_row
    LIMIT 1
""").fetchdf())


# Close database
con.close()

print("\nDATABASE VERIFICATION: PASSED")
