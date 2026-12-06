import sys
from pathlib import Path
import duckdb

try:
    from .validate import validate_database, read_known_issues
except ImportError:
    from validate import validate_database, read_known_issues

DB = "data/warehouse.duckdb"


def load_month(month):
    path = f"data/raw/TB_tickets_{month}.csv"
    known_issues = read_known_issues()
    with duckdb.connect(DB) as con:
        con.execute("SET preserve_insertion_order=true")
        con.execute("SET threads=1")
        con.execute("BEGIN")
        con.execute("""
            CREATE TABLE IF NOT EXISTS raw_tickets (
                load_month VARCHAR, TICKET_ID VARCHAR, CREATED VARCHAR,
                CLOSED VARCHAR, ISSUE VARCHAR, AREA VARCHAR, STATE VARCHAR,
                VIA VARCHAR, CUST_HASH VARCHAR, PLAN VARCHAR,
                source_file VARCHAR, source_row BIGINT, record_fingerprint VARCHAR)
        """)
        columns = {r[1] for r in con.execute("PRAGMA table_info('raw_tickets')").fetchall()}
        if not {"source_file", "source_row", "record_fingerprint"} <= columns:
            raise RuntimeError("Legacy database lacks source-row provenance. Back it up and rebuild with the updated loader.")
        con.execute("""
            CREATE TABLE IF NOT EXISTS run_log (
                run_at TIMESTAMP, load_month VARCHAR, file VARCHAR,
                rows_read BIGINT, rows_loaded BIGINT, rows_set_aside BIGINT)
        """)
        expected_rows = con.execute("SELECT count(*) FROM read_csv(?, all_varchar=true)", [path]).fetchone()[0]
        con.execute("DELETE FROM raw_tickets WHERE load_month = ?", [month])
        con.execute("""
            INSERT INTO raw_tickets
            SELECT ?, TICKET_ID, CREATED, CLOSED, ISSUE, AREA, STATE, VIA,
                   CASE WHEN trim(CUST_ID) = '' THEN NULL ELSE sha256(CUST_ID) END,
                   PLAN, ?, row_number() OVER (), sha256(to_json(src))
            FROM read_csv(?, all_varchar=true) AS src
        """, [month, Path(path).name, path])
        counts = validate_database(con, known_issues)
        rows_read, rows_loaded, rows_set_aside = counts.get(Path(path).name, (0, 0, 0))
        if expected_rows != rows_read:
            raise ValueError("Source file row count mismatch")
        con.execute(
            "INSERT INTO run_log VALUES (now(), ?, ?, ?, ?, ?)",
            [month, path, rows_read, rows_loaded, rows_set_aside],
        )
        con.execute("COMMIT")
    print(f"{month}: read={rows_read} loaded={rows_loaded} set_aside={rows_set_aside}")


def load_all():
    for path in sorted(Path("data/raw").glob("TB_tickets_????_??.csv")):
        load_month(path.stem[-7:])


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "all":
        load_all()
    else:
        load_month(sys.argv[1])
