
"""Check warehouse text values against raw personal identifiers."""

import argparse
import csv
from pathlib import Path

import duckdb

from pipeline.privacy import quote_identifier


DEFAULT_DB = Path("data/warehouse.duckdb")
DEFAULT_RAW_DIR = Path("data/raw")

PERSONAL_FIELDS = (
    "CUST_NAME",
    "PHONE",
    "CUST_ID",
)


def normalize(value):
    """Normalize values for case-insensitive comparison."""

    return str(value or "").strip().casefold()


def read_personal_values(raw_dir):
    """Collect identifiers in memory without displaying them."""

    values = {
        field: set()
        for field in PERSONAL_FIELDS
    }

    files = sorted(
        Path(raw_dir).glob("TB_tickets_????_??.csv")
    )

    if not files:
        raise FileNotFoundError(
            "No monthly source files found."
        )

    for path in files:

        with path.open(
            encoding="utf-8-sig",
            newline="",
        ) as handle:

            reader = csv.DictReader(handle)

            missing = set(PERSONAL_FIELDS) - set(
                reader.fieldnames or []
            )

            if missing:
                raise ValueError(
                    f"Missing required fields in {path.name}"
                )

            for row in reader:

                for field in PERSONAL_FIELDS:

                    value = normalize(row.get(field))

                    if value:
                        values[field].add(value)

    print(f"Raw monthly files inspected: {len(files)}")

    return values


def audit_values(
    db_path=DEFAULT_DB,
    raw_dir=DEFAULT_RAW_DIR,
):
    """Detect exact matches in warehouse text columns."""

    database = Path(db_path)

    if not database.is_file():
        raise FileNotFoundError(
            f"Database does not exist: {database}"
        )

    personal_values = read_personal_values(raw_dir)

    violations = []
    inspected = 0

    with duckdb.connect(
        str(database),
        read_only=True,
    ) as con:

        columns = con.execute("""
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'main'
              AND data_type = 'VARCHAR'
            ORDER BY table_name, ordinal_position
        """).fetchall()

        if not columns:
            raise ValueError(
                "No warehouse text columns found."
            )

        for table, column in columns:

            table_sql = quote_identifier(table)
            column_sql = quote_identifier(column)

            records = con.execute(f"""
                SELECT DISTINCT {column_sql}
                FROM {table_sql}
                WHERE {column_sql} IS NOT NULL
            """).fetchall()

            warehouse_values = {
                normalize(row[0])
                for row in records
                if normalize(row[0])
            }

            inspected += 1

            for field, identifiers in personal_values.items():

                matches = warehouse_values & identifiers

                if matches:
                    violations.append(
                        (
                            table,
                            column,
                            field,
                            len(matches),
                        )
                    )

    print(f"Text columns inspected: {inspected}")

    if violations:

        print("\nPotential personal data matches:")

        for table, column, field, count in violations:

            print(
                f"{table}.{column}: "
                f"{field}, {count} distinct matches"
            )

        raise ValueError(
            "Potential personal data matches require review."
        )

    print("Customer name matches: NONE")
    print("Phone number matches: NONE")
    print("Original customer ID matches: NONE")
    print("PRIVACY VALUE AUDIT: PASSED")

    return {
        "columns_inspected": inspected,
        "violations": 0,
    }


def main():

    parser = argparse.ArgumentParser(
        description="Audit warehouse personal data values."
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help="Warehouse database path.",
    )

    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="Raw source directory.",
    )

    args = parser.parse_args()

    audit_values(
        args.db,
        args.raw_dir,
    )


if __name__ == "__main__":
    main()
