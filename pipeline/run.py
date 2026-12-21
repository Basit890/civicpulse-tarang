
"""Rebuild and verify the CivicPulse warehouse."""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from pipeline.load import load_all
from pipeline.build_warehouse import build
from pipeline.privacy import verify_privacy
from pipeline.privacy_values import audit_values


DEFAULT_DB = Path("data/warehouse.duckdb")

EXPECTED_MONTHS = {
    "2025_11", "2025_12",
    "2026_01", "2026_02", "2026_03",
    "2026_04", "2026_05", "2026_06",
    "2026_07", "2026_08", "2026_09",
    "2026_10",
}

REQUIRED_TABLES = {
    "raw_tickets",
    "loaded",
    "rejects",
    "run_log",
    "area_alias",
    "fact_tickets",
    "dim_area",
    "dim_issue",
    "dim_calendar",
    "daily_tickets",
    "daily_backlog",
}


def check_source_files():
    """Verify that all required source files exist."""

    raw_dir = Path("data/raw")

    files = sorted(
        raw_dir.glob("TB_tickets_????_??.csv")
    )

    months = {
        path.stem[-7:] for path in files
    }

    if months != EXPECTED_MONTHS:
        raise ValueError(
            f"Missing months: "
            f"{sorted(EXPECTED_MONTHS - months)}; "
            f"Unexpected months: "
            f"{sorted(months - EXPECTED_MONTHS)}"
        )

    targets = raw_dir / "TB_tickets_targets.csv"

    if not targets.is_file():
        raise FileNotFoundError(
            "Missing ticket targets file."
        )

    print(f"Source files verified: {len(files)} months")


def verify(db_path):
    """Verify warehouse structure and record reconciliation."""

    with duckdb.connect(
        str(db_path),
        read_only=True,
    ) as con:

        tables = {
            row[0]
            for row in con.execute(
                "SHOW TABLES"
            ).fetchall()
        }

        missing = REQUIRED_TABLES - tables

        if missing:
            raise ValueError(
                f"Missing warehouse tables: {sorted(missing)}"
            )

        raw = con.execute(
            "SELECT COUNT(*) FROM raw_tickets"
        ).fetchone()[0]

        loaded = con.execute(
            "SELECT COUNT(*) FROM loaded"
        ).fetchone()[0]

        rejected = con.execute(
            "SELECT COUNT(*) FROM rejects"
        ).fetchone()[0]

        if raw != loaded + rejected:
            raise ValueError(
                "Record reconciliation failed."
            )

        if raw == 0:
            raise ValueError(
                "Warehouse contains no records."
            )

        months = {
            row[0]
            for row in con.execute(
                "SELECT DISTINCT load_month FROM raw_tickets"
            ).fetchall()
        }

        if months != EXPECTED_MONTHS:
            raise ValueError(
                "Loaded months do not match source months."
            )

        incomplete = con.execute("""
            SELECT COUNT(*)
            FROM rejects
            WHERE reason_code IS NULL
               OR TRIM(reason_code) = ''
               OR source_file IS NULL
               OR TRIM(source_file) = ''
               OR source_row IS NULL
        """).fetchone()[0]

        if incomplete:
            raise ValueError(
                "Incomplete rejection information."
            )

        print(f"Raw records:      {raw:,}")
        print(f"Accepted records: {loaded:,}")
        print(f"Rejected records: {rejected:,}")
        print("Record reconciliation: PASSED")
        print("Warehouse structure: PASSED")

        return {
            "raw": raw,
            "loaded": loaded,
            "rejected": rejected,
        }


def rebuild(db_path=DEFAULT_DB):
    """Build and verify a fresh database before replacing the target."""

    destination = Path(db_path).resolve()

    raw_directory = Path("data/raw").resolve()

    if destination.is_relative_to(raw_directory):
        raise ValueError(
            "Database must not be placed inside the raw directory."
        )

    if destination.suffix.lower() != ".duckdb":
        raise ValueError(
            "Destination must have a .duckdb extension."
        )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    check_source_files()

    wal = Path(str(destination) + ".wal")

    if wal.exists():
        raise RuntimeError(
            "Target database has a WAL file. "
            "Close database connections and check the database "
            "before rebuilding."
        )

    with TemporaryDirectory(
        prefix="civicpulse_rebuild_",
        dir=destination.parent,
    ) as temp_dir:

        staging_db = (
            Path(temp_dir) / "warehouse.duckdb"
        )

        print("\n[1/5] Loading raw files")
        load_all(db_path=staging_db)

        print("\n[2/5] Building warehouse")
        build(db_path=staging_db)

        print("\n[3/5] Verifying warehouse")
        result = verify(staging_db)

        print("\n[4/5] Verifying privacy schema")
        verify_privacy(staging_db)

        print("\n[5/5] Auditing personal data values")
        audit_values(staging_db)

        os.replace(staging_db, destination)

    print("\nPIPELINE REBUILD: PASSED")
    print(f"Database: {destination}")

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Rebuild the CivicPulse warehouse."
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help="Destination database path.",
    )

    args = parser.parse_args()

    rebuild(args.db)


if __name__ == "__main__":
    main()
