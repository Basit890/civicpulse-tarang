
"""Automated acceptance tests for warehouse privacy."""

import csv

import duckdb
import pytest

from pipeline.privacy import verify_privacy
from pipeline.privacy_values import audit_values


def create_database(tmp_path, columns, values):
    """Create a temporary database containing synthetic data."""

    database = tmp_path / "privacy_test.duckdb"

    with duckdb.connect(str(database)) as con:

        con.execute(
            f"CREATE TABLE sample ({columns})"
        )

        placeholders = ", ".join(
            "?" for _ in values
        )

        con.execute(
            f"INSERT INTO sample VALUES ({placeholders})",
            values,
        )

    return database


def create_raw_file(tmp_path):
    """Create synthetic raw personal identifiers."""

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    source = raw_dir / "TB_tickets_2026_03.csv"

    with source.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "CUST_NAME",
                "PHONE",
                "CUST_ID",
            ],
        )

        writer.writeheader()

        writer.writerow({
            "CUST_NAME": "Synthetic Test Customer",
            "PHONE": "0000000001",
            "CUST_ID": "SYNTHETIC-CUSTOMER-001",
        })

    return raw_dir


def test_safe_schema_passes(tmp_path):

    database = create_database(
        tmp_path,
        "area VARCHAR, cust_hash VARCHAR",
        ["Test Area", "a" * 64],
    )

    result = verify_privacy(database)

    assert result["violations"] == 0


@pytest.mark.parametrize(
    "column",
    [
        "CUST_NAME",
        "PHONE",
        "CUST_ID",
        "customer_name",
        "phone_number",
        "email_address",
        "CustomerID",
    ],
)
def test_forbidden_columns_fail(tmp_path, column):

    database = create_database(
        tmp_path,
        f"{column} VARCHAR",
        ["synthetic"],
    )

    with pytest.raises(
        ValueError,
        match="privacy verification failed",
    ):
        verify_privacy(database)


@pytest.mark.parametrize(
    "invalid_hash",
    [
        "plain-text-id",
        "12345",
        "z" * 64,
        "",
    ],
)
def test_invalid_hashes_fail(tmp_path, invalid_hash):

    database = create_database(
        tmp_path,
        "cust_hash VARCHAR",
        [invalid_hash],
    )

    with pytest.raises(ValueError):
        verify_privacy(database)


def test_null_hash_allowed(tmp_path):

    database = create_database(
        tmp_path,
        "cust_hash VARCHAR",
        [None],
    )

    result = verify_privacy(database)

    assert result["violations"] == 0


def test_safe_values_pass(tmp_path):

    raw_dir = create_raw_file(tmp_path)

    database = create_database(
        tmp_path,
        "area VARCHAR, cust_hash VARCHAR",
        ["Test Area", "a" * 64],
    )

    result = audit_values(database, raw_dir)

    assert result["violations"] == 0


@pytest.mark.parametrize(
    "personal_value",
    [
        "Synthetic Test Customer",
        "0000000001",
        "SYNTHETIC-CUSTOMER-001",
        "  synthetic test customer  ",
    ],
)
def test_personal_value_leakage_fails(
    tmp_path,
    personal_value,
):

    raw_dir = create_raw_file(tmp_path)

    database = create_database(
        tmp_path,
        "description VARCHAR",
        [personal_value],
    )

    with pytest.raises(
        ValueError,
        match="Potential personal data matches",
    ):
        audit_values(database, raw_dir)


def test_audit_does_not_print_personal_values(
    tmp_path,
    capsys,
):

    raw_dir = create_raw_file(tmp_path)

    database = create_database(
        tmp_path,
        "description VARCHAR",
        ["Synthetic Test Customer"],
    )

    with pytest.raises(ValueError):
        audit_values(database, raw_dir)

    output = capsys.readouterr().out

    assert "Synthetic Test Customer" not in output
    assert "0000000001" not in output
    assert "SYNTHETIC-CUSTOMER-001" not in output
