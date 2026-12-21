
"""Verify logical consistency between independent warehouse rebuilds."""

import argparse
from pathlib import Path

import duckdb


DEFAULT_FIRST = Path("data/rebuild_test.duckdb")
DEFAULT_SECOND = Path("data/rebuild_test_second.duckdb")

EXCLUDED_COLUMNS = {
    "run_log": {"run_at"},
}


def quote_identifier(name):
    return '"' + name.replace('"', '""') + '"'


def quote_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def get_tables(con, catalog):
    """Return warehouse table names."""

    return {
        row[0]
        for row in con.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_catalog = ?
              AND table_schema = 'main'
              AND table_type = 'BASE TABLE'
        """, [catalog]).fetchall()
    }


def get_columns(con, catalog, table):
    """Return ordered column names and data types."""

    return con.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_catalog = ?
          AND table_schema = 'main'
          AND table_name = ?
        ORDER BY ordinal_position
    """, [catalog, table]).fetchall()


def verify_rebuild(first=DEFAULT_FIRST, second=DEFAULT_SECOND):
    """Compare schemas and complete table contents."""

    first = Path(first).resolve()
    second = Path(second).resolve()

    for database in (first, second):
        if not database.is_file():
            raise FileNotFoundError(
                f"Database not found: {database}"
            )

    if first == second:
        raise ValueError(
            "Two independent databases are required."
        )

    failures = []
    inspected = 0

    with duckdb.connect(":memory:") as con:

        con.execute(
            f"ATTACH {quote_literal(first.as_posix())} "
            "AS first_db (READ_ONLY)"
        )

        con.execute(
            f"ATTACH {quote_literal(second.as_posix())} "
            "AS second_db (READ_ONLY)"
        )

        first_tables = get_tables(con, "first_db")
        second_tables = get_tables(con, "second_db")

        if first_tables != second_tables:
            raise ValueError(
                "Warehouse table sets are different."
            )

        if not first_tables:
            raise ValueError("No warehouse tables found.")

        print("Warehouse table sets: IDENTICAL")
        print()

        for table in sorted(first_tables):

            first_columns = get_columns(
                con, "first_db", table
            )

            second_columns = get_columns(
                con, "second_db", table
            )

            if first_columns != second_columns:

                failures.append(
                    f"{table}: schema mismatch"
                )

                print(f"FAIL: {table}: schema mismatch")
                continue

            excluded = EXCLUDED_COLUMNS.get(
                table, set()
            )

            columns = [
                name
                for name, _ in first_columns
                if name not in excluded
            ]

            if not columns:
                raise ValueError(
                    f"No comparable columns in {table}"
                )

            selected = ", ".join(
                quote_identifier(column)
                for column in columns
            )

            table_sql = quote_identifier(table)

            first_table = f"first_db.main.{table_sql}"
            second_table = f"second_db.main.{table_sql}"

            first_count = con.execute(f"""
                SELECT COUNT(*) FROM {first_table}
            """).fetchone()[0]

            second_count = con.execute(f"""
                SELECT COUNT(*) FROM {second_table}
            """).fetchone()[0]

            first_only = con.execute(f"""
                SELECT COUNT(*)
                FROM (
                    SELECT {selected}
                    FROM {first_table}

                    EXCEPT ALL

                    SELECT {selected}
                    FROM {second_table}
                ) AS differences
            """).fetchone()[0]

            second_only = con.execute(f"""
                SELECT COUNT(*)
                FROM (
                    SELECT {selected}
                    FROM {second_table}

                    EXCEPT ALL

                    SELECT {selected}
                    FROM {first_table}
                ) AS differences
            """).fetchone()[0]

            inspected += 1

            if (
                first_count != second_count
                or first_only
                or second_only
            ):

                failures.append(table)

                print(
                    f"FAIL: {table}: "
                    f"first={first_count:,}, "
                    f"second={second_count:,}, "
                    f"first_only={first_only:,}, "
                    f"second_only={second_only:,}"
                )

            else:

                print(
                    f"PASS: {table}: "
                    f"{first_count:,} identical records"
                )

    print()
    print(f"Tables compared: {inspected}")
    print(f"Failed tables: {len(failures)}")
    print("Excluded metadata: run_log.run_at")

    if failures:
        raise ValueError(
            "Warehouse rebuild consistency check failed."
        )

    print("REBUILD CONSISTENCY: PASSED")

    return {
        "tables_compared": inspected,
        "failed_tables": 0,
    }


def main():

    parser = argparse.ArgumentParser(
        description="Compare independent warehouse rebuilds."
    )

    parser.add_argument(
        "--first",
        type=Path,
        default=DEFAULT_FIRST,
    )

    parser.add_argument(
        "--second",
        type=Path,
        default=DEFAULT_SECOND,
    )

    args = parser.parse_args()

    verify_rebuild(
        args.first,
        args.second,
    )


if __name__ == "__main__":
    main()
