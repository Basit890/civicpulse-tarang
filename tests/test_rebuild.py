
"""Automated tests for warehouse rebuild consistency."""

import duckdb
import pytest

from pipeline.verify_rebuild import verify_rebuild
from pipeline.run import rebuild


def create_database(path, records):
    """Create a temporary warehouse with synthetic records."""

    with duckdb.connect(str(path)) as con:

        con.execute("""
            CREATE TABLE sample (
                record_id INTEGER,
                area VARCHAR,
                volume INTEGER
            )
        """)

        if records:
            con.executemany(
                "INSERT INTO sample VALUES (?, ?, ?)",
                records,
            )

    return path


def test_identical_databases_pass(tmp_path):

    records = [
        (1, "Area A", 10),
        (2, "Area B", 20),
    ]

    first = create_database(
        tmp_path / "first.duckdb",
        records,
    )

    second = create_database(
        tmp_path / "second.duckdb",
        records,
    )

    result = verify_rebuild(first, second)

    assert result["tables_compared"] == 1
    assert result["failed_tables"] == 0


def test_different_row_order_passes(tmp_path):

    records = [
        (1, "Area A", 10),
        (2, "Area B", 20),
    ]

    first = create_database(
        tmp_path / "first.duckdb",
        records,
    )

    second = create_database(
        tmp_path / "second.duckdb",
        list(reversed(records)),
    )

    result = verify_rebuild(first, second)

    assert result["failed_tables"] == 0


def test_changed_values_fail(tmp_path):

    first = create_database(
        tmp_path / "first.duckdb",
        [(1, "Area A", 10)],
    )

    second = create_database(
        tmp_path / "second.duckdb",
        [(1, "Area A", 99)],
    )

    with pytest.raises(
        ValueError,
        match="consistency check failed",
    ):
        verify_rebuild(first, second)


def test_missing_records_fail(tmp_path):

    first = create_database(
        tmp_path / "first.duckdb",
        [
            (1, "Area A", 10),
            (2, "Area B", 20),
        ],
    )

    second = create_database(
        tmp_path / "second.duckdb",
        [(1, "Area A", 10)],
    )

    with pytest.raises(ValueError):
        verify_rebuild(first, second)


def test_duplicate_records_fail(tmp_path):

    first = create_database(
        tmp_path / "first.duckdb",
        [(1, "Area A", 10)],
    )

    second = create_database(
        tmp_path / "second.duckdb",
        [
            (1, "Area A", 10),
            (1, "Area A", 10),
        ],
    )

    with pytest.raises(ValueError):
        verify_rebuild(first, second)


def test_schema_mismatch_fails(tmp_path):

    first = create_database(
        tmp_path / "first.duckdb",
        [(1, "Area A", 10)],
    )

    second = tmp_path / "second.duckdb"

    with duckdb.connect(str(second)) as con:

        con.execute("""
            CREATE TABLE sample (
                record_id INTEGER,
                area VARCHAR
            )
        """)

    with pytest.raises(ValueError):
        verify_rebuild(first, second)


def test_missing_table_fails(tmp_path):

    first = create_database(
        tmp_path / "first.duckdb",
        [(1, "Area A", 10)],
    )

    second = create_database(
        tmp_path / "second.duckdb",
        [(1, "Area A", 10)],
    )

    with duckdb.connect(str(second)) as con:

        con.execute("""
            CREATE TABLE extra_table (
                id INTEGER
            )
        """)

    with pytest.raises(
        ValueError,
        match="table sets are different",
    ):
        verify_rebuild(first, second)


def test_execution_timestamps_are_ignored(tmp_path):

    first = tmp_path / "first.duckdb"
    second = tmp_path / "second.duckdb"

    for path, timestamp in [
        (first, "2026-12-20 10:00:00"),
        (second, "2026-12-20 11:00:00"),
    ]:

        with duckdb.connect(str(path)) as con:

            con.execute("""
                CREATE TABLE run_log (
                    run_at TIMESTAMP,
                    load_month VARCHAR,
                    rows_loaded INTEGER
                )
            """)

            con.execute("""
                INSERT INTO run_log
                VALUES (?, ?, ?)
            """, [
                timestamp,
                "2026_03",
                100,
            ])

    result = verify_rebuild(first, second)

    assert result["failed_tables"] == 0


def test_missing_database_fails(tmp_path):

    first = create_database(
        tmp_path / "first.duckdb",
        [(1, "Area A", 10)],
    )

    second = tmp_path / "missing.duckdb"

    with pytest.raises(FileNotFoundError):
        verify_rebuild(first, second)


def test_same_database_rejected(tmp_path):

    database = create_database(
        tmp_path / "sample.duckdb",
        [(1, "Area A", 10)],
    )

    with pytest.raises(
        ValueError,
        match="independent databases",
    ):
        verify_rebuild(database, database)


def test_invalid_destination_extension(tmp_path):

    destination = tmp_path / "warehouse.csv"

    with pytest.raises(
        ValueError,
        match="duckdb extension",
    ):
        rebuild(destination)

    assert not destination.exists()


def test_raw_directory_is_protected(
    tmp_path,
    monkeypatch,
):

    monkeypatch.chdir(tmp_path)

    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)

    destination = raw_dir / "warehouse.duckdb"

    with pytest.raises(
        ValueError,
        match="raw directory",
    ):
        rebuild(destination)

    assert not destination.exists()
