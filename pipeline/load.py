
import sys
from pathlib import Path

import duckdb

try:
    from .validate import validate_database, read_known_issues
except ImportError:
    from validate import validate_database, read_known_issues


DB = "data/warehouse.duckdb"


def load_month(month, db_path=None):
    """Load and validate one monthly ticket file."""

    path = f"data/raw/TB_tickets_{month}.csv"

    if not Path(path).is_file():
        raise FileNotFoundError(
            f"Source file does not exist: {path}"
        )

    known_issues = read_known_issues()

    with duckdb.connect(str(db_path or DB)) as con:
        con.execute("SET preserve_insertion_order=true")
        con.execute("SET threads=1")
        con.execute("BEGIN")

        con.execute("""
            CREATE TABLE IF NOT EXISTS raw_tickets (
                load_month VARCHAR,
                TICKET_ID VARCHAR,
                CREATED VARCHAR,
                CLOSED VARCHAR,
                ISSUE VARCHAR,
                AREA VARCHAR,
                STATE VARCHAR,
                VIA VARCHAR,
                CUST_HASH VARCHAR,
                PLAN VARCHAR,
                source_file VARCHAR,
                source_row BIGINT,
                record_fingerprint VARCHAR
            )
        """)

        columns = {
            r[1]
            for r in con.execute(
                "PRAGMA table_info('raw_tickets')"
            ).fetchall()
        }

        if not {
            "source_file",
            "source_row",
            "record_fingerprint",
        } <= columns:
            raise RuntimeError(
                "Legacy database lacks source-row provenance. "
                "Back it up and rebuild with the updated loader."
            )

        con.execute("""
            CREATE TABLE IF NOT EXISTS run_log (
                run_at TIMESTAMP,
                load_month VARCHAR,
                file VARCHAR,
                rows_read BIGINT,
                rows_loaded BIGINT,
                rows_set_aside BIGINT
            )
        """)

        expected_rows = con.execute(
            """
            SELECT COUNT(*)
            FROM read_csv(?, all_varchar=true)
            """,
            [path],
        ).fetchone()[0]

        con.execute(
            """
            DELETE FROM raw_tickets
            WHERE load_month = ?
            """,
            [month],
        )

        con.execute("""
            INSERT INTO raw_tickets
            SELECT
                ?,
                TICKET_ID,
                CREATED,
                CLOSED,
                ISSUE,
                AREA,
                STATE,
                VIA,
                CASE
                    WHEN TRIM(CUST_ID) = '' THEN NULL
                    ELSE sha256(CUST_ID)
                END,
                PLAN,
                ?,
                row_number() OVER (),
                sha256(to_json(src))
            FROM read_csv(?, all_varchar=true) AS src
        """, [month, Path(path).name, path])

        counts = validate_database(con, known_issues)

        rows_read, rows_loaded, rows_set_aside = counts.get(
            Path(path).name,
            (0, 0, 0),
        )

        if expected_rows != rows_read:
            raise ValueError(
                "Source file row count mismatch"
            )

        con.execute(
            """
            INSERT INTO run_log
            VALUES (now(), ?, ?, ?, ?, ?)
            """,
            [
                month,
                path,
                rows_read,
                rows_loaded,
                rows_set_aside,
            ],
        )

        con.execute("COMMIT")

    print(
        f"{month}: "
        f"read={rows_read} "
        f"loaded={rows_loaded} "
        f"set_aside={rows_set_aside}"
    )


def load_all(db_path=None):
    """Load and validate all available monthly ticket files."""

    paths = sorted(
        Path("data/raw").glob("TB_tickets_????_??.csv")
    )

    if not paths:
        raise FileNotFoundError(
            "No monthly ticket files found in data/raw."
        )

    for path in paths:
        load_month(
            path.stem[-7:],
            db_path=db_path,
        )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python pipeline/load.py all | YYYY_MM"
        )

    if sys.argv[1] == "all":
        load_all()
    else:
        load_month(sys.argv[1])
