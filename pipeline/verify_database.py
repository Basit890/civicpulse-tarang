
"""Verify warehouse integrity without exposing individual records."""

import argparse
from pathlib import Path

import duckdb


DEFAULT_DB = Path("data/warehouse.duckdb")


def verify_database(db_path=DEFAULT_DB):
    """Verify record reconciliation and rejection information."""

    database = Path(db_path)

    if not database.is_file():
        raise FileNotFoundError(
            f"Database does not exist: {database}"
        )

    with duckdb.connect(
        str(database),
        read_only=True,
    ) as con:

        print("\nAvailable tables:")

        tables = con.execute("""
            SHOW TABLES
        """).fetchall()

        for table in tables:
            print(f"  {table[0]}")

        loaded_count = con.execute("""
            SELECT COUNT(*) FROM loaded
        """).fetchone()[0]

        rejected_count = con.execute("""
            SELECT COUNT(*) FROM rejects
        """).fetchone()[0]

        raw_count = con.execute("""
            SELECT COUNT(*) FROM raw_tickets
        """).fetchone()[0]

        print("\nRecord reconciliation:")
        print(f"Raw records:      {raw_count:,}")
        print(f"Loaded records:   {loaded_count:,}")
        print(f"Rejected records: {rejected_count:,}")

        if raw_count != loaded_count + rejected_count:
            raise ValueError("Reconciliation failed.")

        if raw_count == 0:
            raise ValueError("Warehouse contains no records.")

        print("Reconciliation: PASSED")

        print("\nRejection summary:")

        rejection_summary = con.execute("""
            SELECT reason_code, COUNT(*) AS total
            FROM rejects
            GROUP BY reason_code
            ORDER BY total DESC, reason_code
        """).fetchall()

        for reason, total in rejection_summary:
            print(f"  {reason}: {total:,}")

        missing_information = con.execute("""
            SELECT COUNT(*)
            FROM rejects
            WHERE reason_code IS NULL
               OR TRIM(reason_code) = ''
               OR source_file IS NULL
               OR TRIM(source_file) = ''
               OR source_row IS NULL
        """).fetchone()[0]

        if missing_information:
            raise ValueError(
                "Incomplete rejection information."
            )

        print("\nRejection information: PASSED")
        print("Individual record output: DISABLED")

    print("\nDATABASE VERIFICATION: PASSED")

    return {
        "raw": raw_count,
        "loaded": loaded_count,
        "rejected": rejected_count,
    }


def main():

    parser = argparse.ArgumentParser(
        description="Verify warehouse integrity."
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help="Warehouse database path.",
    )

    args = parser.parse_args()

    verify_database(args.db)


if __name__ == "__main__":
    main()
