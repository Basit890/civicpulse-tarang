"""Acceptance tests for provisional baseline reporting."""

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
QUERIES = REPORT / "queries"
DATABASE = ROOT / "data" / "warehouse.duckdb"


def read_sql(filename):
    return (QUERIES / filename).read_text(
        encoding="utf-8-sig"
    )


@pytest.fixture(scope="module")
def con():
    if not DATABASE.is_file():
        pytest.skip("Local warehouse is unavailable")

    connection = duckdb.connect(
        str(DATABASE),
        read_only=True
    )

    try:
        for filename in [
            "00_canonical_faults.sql",
            "00_repeat_base.sql",
            "06_ftr_base.sql"
        ]:
            connection.execute(read_sql(filename))

        yield connection

    finally:
        connection.close()


def query(con, filename, params=None):
    return con.execute(
        read_sql(filename),
        params or []
    ).fetchdf()


def test_canonical_ticket_uniqueness(con):
    total, unique = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT ticket_id)
        FROM canonical_fault_tickets
    """).fetchone()

    assert total == unique
    assert total > 0


def test_fault_only_scope(con):
    invalid = con.execute("""
        SELECT COUNT(*)
        FROM canonical_fault_tickets
        WHERE is_fault IS DISTINCT FROM TRUE
           OR issue_standard IN (
               'INSTALLATION', 'BILLING'
           )
    """).fetchone()[0]

    assert invalid == 0


def test_repeat_customer_eligibility(con):
    invalid = con.execute("""
        SELECT COUNT(*)
        FROM repeat_ticket_analysis
        WHERE cust_hash IS NULL
           OR TRIM(cust_hash) = ''
    """).fetchone()[0]

    assert invalid == 0


def test_repeat_seven_day_rule(con):
    invalid = con.execute("""
        SELECT COUNT(*)
        FROM repeat_ticket_analysis
        WHERE is_repeat IS DISTINCT FROM
            CASE
                WHEN previous_created_at IS NOT NULL
                 AND created_at <= previous_created_at
                     + INTERVAL '7 days'
                THEN 1
                ELSE 0
            END
    """).fetchone()[0]

    assert invalid == 0


def test_repeat_boundary_synthetic():
    connection = duckdb.connect(":memory:")

    try:
        connection.execute("""
            CREATE TABLE canonical_fault_tickets (
                ticket_id VARCHAR,
                cust_hash VARCHAR,
                area_name VARCHAR,
                issue_standard VARCHAR,
                created_at TIMESTAMP,
                closed_at TIMESTAMP,
                state VARCHAR
            )
        """)

        connection.execute("""
            INSERT INTO canonical_fault_tickets VALUES
            ('T1', 'A', 'AREA1', 'SLOW SPEED',
             '2026-01-01 10:00:00', NULL, 'OPEN'),

            ('T2', 'A', 'AREA1', 'SLOW SPEED',
             '2026-01-08 10:00:00', NULL, 'OPEN'),

            ('T3', 'A', 'AREA1', 'SLOW SPEED',
             '2026-01-15 10:00:01', NULL, 'OPEN'),

            ('T4', 'A', 'AREA1', 'NO INTERNET',
             '2026-01-16 10:00:00', NULL, 'OPEN'),

            ('T5', 'B', 'AREA1', 'SLOW SPEED',
             '2026-01-08 10:00:00', NULL, 'OPEN'),

            ('T6', NULL, 'AREA1', 'SLOW SPEED',
             '2026-01-08 10:00:00', NULL, 'OPEN')
        """)

        connection.execute(
            read_sql("00_repeat_base.sql")
        )

        actual = dict(connection.execute("""
            SELECT ticket_id, is_repeat
            FROM repeat_ticket_analysis
        """).fetchall())

        assert actual == {
            "T1": 0,
            "T2": 1,
            "T3": 0,
            "T4": 0,
            "T5": 0
        }

    finally:
        connection.close()


def test_repeat_summary_reconciliation(con):
    summary = query(
        con, "01_repeat_summary.sql"
    ).iloc[0]

    assert (
        summary["repeat_tickets"]
        + summary["non_repeat_tickets"]
        == summary["eligible_tickets"]
    )

    expected = (
        100 * summary["repeat_tickets"]
        / summary["eligible_tickets"]
    )

    assert abs(
        expected - summary["repeat_rate_pct"]
    ) <= 0.005001


@pytest.mark.parametrize("filename", [
    "02_repeat_by_area.sql",
    "03_repeat_by_issue.sql",
    "04_repeat_by_month.sql"
])
def test_repeat_group_reconciliation(con, filename):
    summary = query(
        con, "01_repeat_summary.sql"
    ).iloc[0]

    grouped = query(con, filename)

    for column in [
        "eligible_tickets",
        "repeat_tickets"
    ]:
        assert (
            grouped[column].sum()
            == summary[column]
        )


def test_ftr_eligibility(con):
    invalid = con.execute("""
        SELECT COUNT(*)
        FROM ftr_ticket_analysis
        WHERE cust_hash IS NULL
           OR TRIM(cust_hash) = ''
           OR closed_at IS NULL
           OR closed_at < created_at
           OR closed_at + INTERVAL '7 days'
              >= TIMESTAMP '2026-11-01 00:00:00'
    """).fetchone()[0]

    assert invalid == 0


def test_ftr_summary_reconciliation(con):
    summary = query(
        con, "07_ftr_summary.sql"
    ).iloc[0]

    assert (
        summary["successful_ftr"]
        + summary["unsuccessful_ftr"]
        == summary["eligible_resolutions"]
    )

    expected = (
        100 * summary["successful_ftr"]
        / summary["eligible_resolutions"]
    )

    assert abs(
        expected - summary["ftr_pct"]
    ) <= 0.005001


def test_ftr_group_reconciliation(con):
    summary = query(
        con, "07_ftr_summary.sql"
    ).iloc[0]

    for filename in [
        "08_ftr_by_area.sql",
        "09_ftr_by_month.sql",
        "10_ftr_by_issue.sql"
    ]:
        grouped = query(con, filename)

        for column in [
            "eligible_resolutions",
            "successful_ftr",
            "unsuccessful_ftr"
        ]:
            assert (
                grouped[column].sum()
                == summary[column]
            )


def test_weekly_backlog_reconciliation(con):
    df = query(
        con,
        "11_weekly_ticket_position.sql",
        [date(2026, 10, 25)]
    )

    assert not df.empty
    assert df["area_name"].is_unique

    assert (
        df["brought_forward"]
        + df["created"]
        - df["resolved"]
        == df["pending"]
    ).all()

    assert (
        df["beyond_time"]
        + df["pending_unknown_sla"]
        <= df["pending"]
    ).all()

    assert (
        df.select_dtypes(include="number") >= 0
    ).all().all()


@pytest.mark.parametrize("month", [
    date(2026, 3, 1),
    date(2026, 10, 1)
])
def test_monthly_percentage_calculations(con, month):
    df = query(
        con,
        "12_monthly_service_report.sql",
        [month]
    )

    assert not df.empty
    assert df["area_name"].is_unique

    for numerator, denominator, rate in [
        ("within_time", "sla_eligible",
         "within_time_pct"),

        ("repeat_tickets", "repeat_eligible",
         "repeat_rate_pct"),

        ("successful_ftr", "ftr_eligible",
         "ftr_pct")
    ]:
        assert (df[numerator] >= 0).all()
        assert (df[denominator] >= 0).all()

        assert (
            df[numerator] <= df[denominator]
        ).all()

        assert (
            df[denominator] <= df["tickets"]
        ).all()

        valid = df[denominator] > 0

        calculated = (
            100 * df.loc[valid, numerator]
            / df.loc[valid, denominator]
        )

        difference = (
            calculated - df.loc[valid, rate]
        ).abs()

        assert (difference <= 0.050001).all()
        assert df.loc[~valid, rate].isna().all()


@pytest.mark.parametrize("month", [
    date(2026, 3, 1),
    date(2026, 10, 1)
])
def test_monthly_repeat_consistency(con, month):
    monthly = query(
        con,
        "12_monthly_service_report.sql",
        [month]
    )

    trend = query(
        con, "04_repeat_by_month.sql"
    )

    period = month.strftime("%Y-%m")

    row = trend.loc[
        trend["reporting_month"] == period
    ].iloc[0]

    assert (
        monthly["repeat_tickets"].sum()
        == row["repeat_tickets"]
    )

    assert (
        monthly["repeat_eligible"].sum()
        == row["eligible_tickets"]
    )


def test_savings_scenario(con):
    df = query(
        con, "05_savings_scenario.sql"
    )

    assert len(df) == 5
    assert df["area_name"].is_unique

    assert not (
        df["area_name"].str.lower()
        == "unallocated"
    ).any()

    assert (
        df["annual_avoidable_repeats"] >= 0
    ).all()

    assert (
        df["annual_avoidable_repeats"]
        <= df["repeat_tickets"]
    ).all()

    difference = (
        df["annual_avoidable_repeats"] / 12
        - df["monthly_avoidable_repeats"]
    ).abs()

    assert (difference <= 0.01).all()


def test_findings_report_structure():
    path = REPORT / "findings.md"

    assert path.is_file()

    text = path.read_text(
        encoding="utf-8-sig"
    )

    assert "TARANG BROADBAND PRIVATE LIMITED" in text

    figures = [
        line for line in text.splitlines()
        if line.strip().startswith("![")
    ]

    recommendations = [
        line for line in text.splitlines()
        if line.strip().startswith(
            "### Recommendation "
        )
    ]

    assert len(figures) == 6
    assert len(recommendations) == 3

    for figure in figures:
        image_path = figure.split(
            "](", 1
        )[1].split(")", 1)[0]

        assert (REPORT / image_path).is_file()


def test_report_query_inventory():
    expected = [
        "00_canonical_faults.sql",
        "00_repeat_base.sql",
        "01_repeat_summary.sql",
        "02_repeat_by_area.sql",
        "03_repeat_by_issue.sql",
        "04_repeat_by_month.sql",
        "05_savings_scenario.sql",
        "06_ftr_base.sql",
        "07_ftr_summary.sql",
        "08_ftr_by_area.sql",
        "09_ftr_by_month.sql",
        "10_ftr_by_issue.sql",
        "11_weekly_ticket_position.sql",
        "12_monthly_service_report.sql"
    ]

    for filename in expected:
        assert (QUERIES / filename).is_file()


def test_canonical_duplicate_selection():
    connection = duckdb.connect(":memory:")

    try:
        connection.execute("""
            CREATE TABLE fact_tickets (
                ticket_id VARCHAR,
                is_fault BOOLEAN,
                source_file VARCHAR,
                source_row INTEGER,
                via VARCHAR
            )
        """)

        connection.execute("""
            INSERT INTO fact_tickets VALUES
            ('T1', TRUE, 'a.csv', 1, 'APP'),
            ('T1', TRUE, 'a.csv', 2, 'PHONE'),
            ('T2', TRUE, 'a.csv', 3, 'APP'),
            ('T3', FALSE, 'a.csv', 4, 'PHONE')
        """)

        connection.execute(
            read_sql("00_canonical_faults.sql")
        )

        actual = connection.execute("""
            SELECT ticket_id, source_row
            FROM canonical_fault_tickets
            ORDER BY ticket_id
        """).fetchall()

        assert actual == [
            ("T1", 1),
            ("T2", 3)
        ]

        assert connection.execute("""
            SELECT COUNT(*) FROM fact_tickets
        """).fetchone()[0] == 4

    finally:
        connection.close()


def test_ftr_boundary_synthetic():
    connection = duckdb.connect(":memory:")

    try:
        connection.execute("""
            CREATE TABLE canonical_fault_tickets (
                ticket_id VARCHAR,
                cust_hash VARCHAR,
                area_name VARCHAR,
                issue_standard VARCHAR,
                created_at TIMESTAMP,
                closed_at TIMESTAMP,
                state VARCHAR
            )
        """)

        connection.execute("""
            INSERT INTO canonical_fault_tickets VALUES

            ('T1', 'A', 'AREA1', 'SLOW SPEED',
             '2026-01-01 08:00:00',
             '2026-01-01 10:00:00', 'CLOSED'),

            ('T2', 'A', 'AREA1', 'SLOW SPEED',
             '2026-01-08 10:00:00',
             NULL, 'OPEN'),

            ('T3', 'B', 'AREA1', 'SLOW SPEED',
             '2026-01-01 08:00:00',
             '2026-01-01 10:00:00', 'RESOLVED'),

            ('T4', 'B', 'AREA1', 'SLOW SPEED',
             '2026-01-08 10:00:01',
             NULL, 'OPEN'),

            ('T5', 'C', 'AREA1', 'SLOW SPEED',
             '2026-10-28 08:00:00',
             '2026-10-28 10:00:00', 'CLOSED'),

            ('T6', NULL, 'AREA1', 'SLOW SPEED',
             '2026-01-01 08:00:00',
             '2026-01-01 10:00:00', 'CLOSED'),

            ('T7', 'D', 'AREA1', 'SLOW SPEED',
             '2026-01-01 08:00:00',
             '2026-01-01 10:00:00', 'CLOSED'),

            ('T8', 'D', 'AREA1', 'NO INTERNET',
             '2026-01-02 10:00:00',
             NULL, 'OPEN')
        """)

        connection.execute(
            read_sql("06_ftr_base.sql")
        )

        actual = dict(connection.execute("""
            SELECT ticket_id, is_ftr
            FROM ftr_ticket_analysis
        """).fetchall())

        assert actual == {
            "T1": 0,
            "T3": 1,
            "T7": 1
        }

    finally:
        connection.close()


def test_historical_march_stability_simulation():
    if not DATABASE.is_file():
        pytest.skip("Local warehouse is unavailable")

    connection = duckdb.connect(
        str(DATABASE), read_only=True
    )

    try:
        def snapshot(cutoff):
            canonical_sql = read_sql(
                "00_canonical_faults.sql"
            )

            connection.execute(canonical_sql)

            connection.execute(f"""
                CREATE OR REPLACE TEMP TABLE
                historical_fault_tickets AS
                SELECT *
                FROM canonical_fault_tickets
                WHERE created_at <
                    TIMESTAMP '{cutoff}'
            """)

            connection.execute("""
                CREATE OR REPLACE TEMP VIEW
                canonical_fault_tickets AS
                SELECT *
                FROM historical_fault_tickets
            """)

            connection.execute(
                read_sql("00_repeat_base.sql")
            )

            ftr_sql = read_sql(
                "06_ftr_base.sql"
            ).replace(
                "2026-11-01 00:00:00",
                cutoff
            )

            connection.execute(ftr_sql)

            return query(
                connection,
                "12_monthly_service_report.sql",
                [date(2026, 3, 1)]
            ).sort_values(
                "area_name"
            ).reset_index(drop=True)

        before = snapshot("2026-10-01 00:00:00")
        after = snapshot("2026-11-01 00:00:00")

        pd.testing.assert_frame_equal(
            before,
            after,
            check_dtype=False
        )

    finally:
        connection.close()


def test_savings_benchmark_accuracy(con):
    summary = query(
        con, "01_repeat_summary.sql"
    ).iloc[0]

    areas = query(
        con, "02_repeat_by_area.sql"
    )

    savings = query(
        con, "05_savings_scenario.sql"
    )

    benchmark = (
        summary["repeat_tickets"]
        / summary["eligible_tickets"]
    )

    ranked = areas.loc[
        areas["area_name"].str.lower()
        != "unallocated"
    ].sort_values(
        ["repeat_tickets", "area_name"],
        ascending=[False, True]
    ).head(5)

    assert set(savings["area_name"]) == set(
        ranked["area_name"]
    )

    expected = (
        savings["eligible_tickets"]
        * benchmark
    )

    avoidable = (
        savings["repeat_tickets"] - expected
    ).clip(lower=0)

    assert (
        (
            savings["expected_repeats"]
            - expected
        ).abs() <= 0.005001
    ).all()

    assert (
        (
            savings["annual_avoidable_repeats"]
            - avoidable
        ).abs() <= 0.005001
    ).all()


def test_operational_report_regeneration(tmp_path):
    import importlib.util
    import hashlib

    if not DATABASE.is_file():
        pytest.skip("Local warehouse is unavailable")

    def checksum(path):
        digest = hashlib.sha256()

        with path.open("rb") as stream:
            for block in iter(
                lambda: stream.read(1024 * 1024),
                b""
            ):
                digest.update(block)

        return digest.hexdigest()

    before = checksum(DATABASE)

    spec = importlib.util.spec_from_file_location(
        "operational_reports",
        REPORT / "generate_operational_reports.py"
    )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    module.OUTPUT_DIR = tmp_path / "operational"
    module.EVIDENCE_DIR = tmp_path / "evidence"

    module.OUTPUT_DIR.mkdir()
    module.EVIDENCE_DIR.mkdir()

    connection = duckdb.connect(
        str(DATABASE), read_only=True
    )

    try:
        module.prepare_views(connection)

        module.generate_weekly(
            connection, date(2026, 10, 25)
        )

        module.generate_monthly(
            connection, date(2026, 10, 1)
        )

    finally:
        connection.close()

    assert len(list(
        module.OUTPUT_DIR.glob("*.html")
    )) == 2

    assert len(list(
        module.EVIDENCE_DIR.glob("*.csv")
    )) == 2

    for path in module.OUTPUT_DIR.glob("*.html"):
        content = path.read_text(encoding="utf-8")

        for required in [
            "TARANG BROADBAND PRIVATE LIMITED",
            "Registered Office",
            "CIN:",
            "Prepared by",
            "Checked by",
            "Approved by",
            "Provisional baseline",
            "Confidential",
            "Total"
        ]:
            assert required in content

    assert checksum(DATABASE) == before


def test_operational_report_percentage_helpers():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "operational_reports",
        REPORT / "generate_operational_reports.py"
    )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.percentage(5, 10) == 50.0
    assert module.percentage(0, 10) == 0.0
    assert module.percentage(0, 0) is None

    assert module.format_pct(None) == "N/A"
    assert module.format_pct(93.46) == "93.5%"
    assert module.format_count(2182) == "2,182"

def test_repeat_rate_valid_range(con):
    summary = query(con, "01_repeat_summary.sql")
    assert not summary.empty

    rate = summary["repeat_rate_pct"]
    assert rate.notna().all()
    assert (rate >= 0).all()
    assert (rate <= 100).all()