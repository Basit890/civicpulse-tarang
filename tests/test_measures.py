import duckdb
from metrics import measures


def make_con():
    con = duckdb.connect(":memory:")
    con.execute("""
        CREATE TABLE fact_tickets AS SELECT * FROM (VALUES
          ('T1', TIMESTAMP '2026-01-01 10:00', TIMESTAMP '2026-01-01 12:00', 2.0, 'ALUVA', 'NO INTERNET', TRUE),
          ('T2', TIMESTAMP '2026-01-02 10:00', TIMESTAMP '2026-01-02 14:00', 4.0, 'ALUVA', 'NO INTERNET', TRUE),
          ('T3', TIMESTAMP '2026-01-03 10:00', TIMESTAMP '2026-01-03 20:00', 10.0, 'ALUVA', 'SLOW SPEED', TRUE),
          ('T4', TIMESTAMP '2026-01-04 10:00', NULL, NULL, 'KALOOR', 'NO INTERNET', TRUE),
          ('T5', TIMESTAMP '2026-01-05 10:00', TIMESTAMP '2026-01-05 11:00', 1.0, 'ALUVA', 'BILLING', FALSE)
        ) AS t(ticket_id, created_at, closed_at, hours_to_close, area_name, issue_standard, is_fault)
    """)
    con.execute("""ALTER TABLE fact_tickets ALTER hours_to_close TYPE DOUBLE
    """)
    return con


def test_volume_counts_faults_only():
    # T1..T4 are faults; T5 is BILLING and must be excluded
    assert measures.volume(make_con(), "2026-01-01", "2026-01-31") == 4


def test_volume_filters_by_area():
    assert measures.volume(make_con(), "2026-01-01", "2026-01-31", area="KALOOR") == 1


def test_median_hours_to_close():
    # closed faults: 2, 4, 10 -> median 4 (open T4 and non-fault T5 ignored)
    assert measures.median_hours_to_close(make_con(), "2026-01-01", "2026-01-31") == 4.0


def test_p90_hours_to_close():
    # closed hours 2, 4, 10: 90th percentile interpolates to 4 + 0.8 * (10 - 4) = 8.8
    result = measures.p90_hours_to_close(make_con(), "2026-01-01", "2026-01-31")
    assert abs(result - 8.8) < 1e-9


def test_open_backlog_counts_faults_not_closed_yet():
    # on 2026-01-02: T1 closed 01-01, T2 closed 01-02 (same day, so closed), T4 not yet created
    assert measures.open_backlog(make_con(), "2026-01-02") == 0
    # on 2026-01-04: T3 closed 01-03, T4 created and still open -> 1
    assert measures.open_backlog(make_con(), "2026-01-04") == 1
    # on 2026-01-31: only T4 never closed -> 1 (T5 is BILLING, excluded)
    assert measures.open_backlog(make_con(), "2026-01-31") == 1


def test_share_closed_within_allowed():
    con = make_con()
    con.execute("ALTER TABLE fact_tickets ADD COLUMN customer_type VARCHAR")
    con.execute("UPDATE fact_tickets SET customer_type = 'HOME'")
    con.execute("UPDATE fact_tickets SET customer_type = 'BUSINESS' WHERE ticket_id = 'T2'")
    con.execute("UPDATE fact_tickets SET customer_type = 'UNKNOWN' WHERE ticket_id = 'T3'")
    con.execute("""CREATE TABLE dim_issue AS SELECT * FROM (VALUES
        ('NO INTERNET', 24, 3), ('SLOW SPEED', 48, 8)) AS t(issue_standard, home_hours_allowed, business_hours_allowed)""")
    # T1: home, 2h <= 24 -> within. T2: business, 4h > 3 -> late. T3 unknown plan: excluded.
    assert measures.share_closed_within_allowed(con, "2026-01-01", "2026-01-31") == 0.5
