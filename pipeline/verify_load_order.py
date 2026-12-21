
"""Verify that monthly ingestion order does not affect analytical results."""

from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from pipeline.load import load_month
from pipeline.build_warehouse import build
from pipeline.verify_rebuild import (
    get_tables,
    get_columns,
    quote_identifier,
    quote_literal,
)


REPEAT_SQL = """
WITH canonical_faults AS (
    SELECT *
    FROM fact_tickets
    WHERE is_fault = TRUE
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY ticket_id
        ORDER BY source_file, source_row
    ) = 1
),
ordered_tickets AS (
    SELECT
        ticket_id,
        area_name,
        issue_standard,
        created_at,
        LAG(created_at) OVER (
            PARTITION BY TRIM(cust_hash), issue_standard
            ORDER BY created_at, ticket_id
        ) AS previous_created_at
    FROM canonical_faults
    WHERE cust_hash IS NOT NULL
      AND TRIM(cust_hash) <> ''
)
SELECT
    area_name,
    issue_standard,
    COUNT(*) AS eligible_tickets,
    COUNT(*) FILTER (
        WHERE previous_created_at IS NOT NULL
          AND created_at <=
              previous_created_at + INTERVAL '7 days'
    ) AS repeat_tickets
FROM ordered_tickets
GROUP BY area_name, issue_standard
ORDER BY area_name, issue_standard
"""


def calculate_metrics(database):
    """Calculate aggregate repeat metrics."""

    with duckdb.connect(
        str(database), read_only=True
    ) as con:

        results = {}

        for table in [
            "raw_tickets",
            "loaded",
            "rejects",
            "fact_tickets",
        ]:
            results[table] = con.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

        breakdown = con.execute(
            REPEAT_SQL
        ).fetchall()

        eligible = sum(row[2] for row in breakdown)
        repeats = sum(row[3] for row in breakdown)

        results["eligible_tickets"] = eligible
        results["repeat_tickets"] = repeats

        results["repeat_rate"] = (
            round(100 * repeats / eligible, 2)
            if eligible else 0
        )

        log_count, invalid_logs = con.execute("""
            SELECT
                COUNT(*),
                COUNT(*) FILTER (
                    WHERE rows_read <>
                          rows_loaded + rows_set_aside
                )
            FROM run_log
        """).fetchone()

        if log_count != 12 or invalid_logs:
            raise ValueError(
                "Run-log reconciliation failed."
            )

        return results, breakdown


def compare_warehouse_tables(first, second):
    """Compare complete analytical table contents."""

    with duckdb.connect(":memory:") as con:

        con.execute(
            f"ATTACH {quote_literal(first.as_posix())} "
            "AS forward_db (READ_ONLY)"
        )

        con.execute(
            f"ATTACH {quote_literal(second.as_posix())} "
            "AS reverse_db (READ_ONLY)"
        )

        tables = get_tables(con, "forward_db")

        if tables != get_tables(con, "reverse_db"):
            raise ValueError("Table sets differ.")

        for table in sorted(tables):

            first_columns = get_columns(
                con, "forward_db", table
            )

            second_columns = get_columns(
                con, "reverse_db", table
            )

            if first_columns != second_columns:
                raise ValueError(
                    f"Schema mismatch: {table}"
                )

            # Run logs describe ingestion events rather
            # than final analytical warehouse contents.
            if table == "run_log":
                print(
                    "SKIP: run_log content comparison "
                    "(reconciliation checked separately)"
                )
                continue

            name = quote_identifier(table)

            first_table = f"forward_db.main.{name}"
            second_table = f"reverse_db.main.{name}"

            first_only = con.execute(f"""
                SELECT COUNT(*)
                FROM (
                    SELECT * FROM {first_table}
                    EXCEPT ALL
                    SELECT * FROM {second_table}
                ) AS differences
            """).fetchone()[0]

            second_only = con.execute(f"""
                SELECT COUNT(*)
                FROM (
                    SELECT * FROM {second_table}
                    EXCEPT ALL
                    SELECT * FROM {first_table}
                ) AS differences
            """).fetchone()[0]

            if first_only or second_only:
                raise ValueError(
                    f"Content mismatch: {table}; "
                    f"forward_only={first_only}; "
                    f"reverse_only={second_only}"
                )

            print(f"PASS: {table} contents identical")


def verify_load_order():
    """Build and compare forward and reverse databases."""

    months = sorted(
        path.stem[-7:]
        for path in Path("data/raw").glob(
            "TB_tickets_????_??.csv"
        )
    )

    expected = (
        ["2025_11", "2025_12"]
        + [f"2026_{month:02d}" for month in range(1, 11)]
    )

    if months != expected:
        raise ValueError(
            "Expected all 12 monthly source files."
        )

    with TemporaryDirectory(
        prefix="load_order_", dir="data"
    ) as directory:

        forward_db = (
            Path(directory) / "forward.duckdb"
        ).resolve()

        reverse_db = (
            Path(directory) / "reverse.duckdb"
        ).resolve()

        print("\n[1/4] Forward-order ingestion")

        for month in months:
            load_month(month, db_path=forward_db)

        print("\n[2/4] Build forward warehouse")

        build(db_path=forward_db)

        print("\n[3/4] Reverse-order ingestion")

        for month in reversed(months):
            load_month(month, db_path=reverse_db)

        print("\n[4/4] Build reverse warehouse")

        build(db_path=reverse_db)

        forward, forward_breakdown = (
            calculate_metrics(forward_db)
        )

        reverse, reverse_breakdown = (
            calculate_metrics(reverse_db)
        )

        print("\nLOAD ORDER METRIC COMPARISON")

        for metric in forward:
            status = (
                "PASS"
                if forward[metric] == reverse[metric]
                else "FAIL"
            )

            print(
                f"{metric}: "
                f"forward={forward[metric]}, "
                f"reverse={reverse[metric]}, "
                f"{status}"
            )

        if forward != reverse:
            raise ValueError(
                "Aggregate metric comparison failed."
            )

        if forward_breakdown != reverse_breakdown:
            raise ValueError(
                "Area and issue breakdown comparison failed."
            )

        print("\nPASS: Area and issue repeat breakdowns")
        print("PASS: Both run logs reconcile")

        print("\nWAREHOUSE CONTENT COMPARISON")

        compare_warehouse_tables(
            forward_db, reverse_db
        )

    print("\nLOAD ORDER INDEPENDENCE: PASSED")


if __name__ == "__main__":
    verify_load_order()
