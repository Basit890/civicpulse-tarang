
"""Automated privacy verification for the CivicPulse warehouse."""

import argparse
import re
from pathlib import Path

import duckdb


DEFAULT_DB = Path("data/warehouse.duckdb")

FORBIDDEN_COLUMNS = {
    "cust_id",
    "customer_id",
    "cust_name",
    "customer_name",
    "full_name",
    "first_name",
    "last_name",
    "phone",
    "phone_number",
    "mobile",
    "mobile_number",
    "email",
    "email_address",
    "street_address",
}


def normalize_column(name):
    """Normalize column names for case-insensitive checks."""

    return re.sub(
        r"[^a-z0-9]",
        "",
        name.lower(),
    )


def quote_identifier(name):
    """Safely quote a SQL identifier."""

    return '"' + name.replace('"', '""') + '"'


def verify_privacy(db_path=DEFAULT_DB):
    """Check warehouse schemas and customer hash formats."""

    database = Path(db_path)

    if not database.is_file():
        raise FileNotFoundError(
            f"Database does not exist: {database}"
        )

    forbidden = {
        normalize_column(name)
        for name in FORBIDDEN_COLUMNS
    }

    violations = []

    with duckdb.connect(
        str(database),
        read_only=True,
    ) as con:

        tables = con.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'main'
            ORDER BY table_name
        """).fetchall()

        if not tables:
            raise ValueError("No warehouse tables found.")

        columns = con.execute("""
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'main'
            ORDER BY table_name, ordinal_position
        """).fetchall()

        for table, column in columns:

            normalized = normalize_column(column)

            if normalized in forbidden:
                violations.append(
                    f"Forbidden column: {table}.{column}"
                )

            if normalized in {
                "custhash",
                "customerhash",
                "recordfingerprint",
            }:

                table_sql = quote_identifier(table)
                column_sql = quote_identifier(column)

                invalid = con.execute(f"""
                    SELECT COUNT(*)
                    FROM {table_sql}
                    WHERE {column_sql} IS NOT NULL
                      AND NOT regexp_full_match(
                          CAST({column_sql} AS VARCHAR),
                          '[0-9a-f]{{64}}'
                      )
                """).fetchone()[0]

                if invalid:
                    violations.append(
                        f"Invalid hash format: "
                        f"{table}.{column} "
                        f"({invalid} records)"
                    )

        print(f"Tables inspected: {len(tables)}")
        print(f"Columns inspected: {len(columns)}")

    if violations:

        for violation in violations:
            print(f"FAIL: {violation}")

        raise ValueError(
            "Warehouse privacy verification failed."
        )

    print("Forbidden personal data columns: NONE")
    print("Customer hash format: PASSED")
    print("WAREHOUSE PRIVACY SCHEMA CHECK: PASSED")

    return {
        "tables": len(tables),
        "columns": len(columns),
        "violations": 0,
    }


def main():

    parser = argparse.ArgumentParser(
        description="Verify warehouse privacy."
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
    )

    args = parser.parse_args()

    verify_privacy(args.db)


if __name__ == "__main__":
    main()
