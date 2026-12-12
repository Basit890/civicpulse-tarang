"""All business measures, defined once. Nothing else in the repo calculates them.

Every function reads from the warehouse table fact_tickets (fault tickets only,
is_fault = TRUE) and takes an open DuckDB connection.
"""


def _filters(area, issue):
    """Extra WHERE clauses and parameters for the optional area and issue filters."""
    sql, params = "", []
    if area:
        sql += " AND area_name = ?"
        params.append(area)
    if issue:
        sql += " AND issue_standard = ?"
        params.append(issue)
    return sql, params


def volume(con, start, end, area=None, issue=None):
    """Number of fault tickets opened between start and end (by created date)."""
    extra, params = _filters(area, issue)
    return con.execute(
        "SELECT count(*) FROM fact_tickets WHERE is_fault"
        " AND CAST(created_at AS DATE) BETWEEN ? AND ?" + extra,
        [start, end] + params,
    ).fetchone()[0]


def median_hours_to_close(con, start, end, area=None, issue=None):
    """Median of hours_to_close for fault tickets closed in the period."""
    extra, params = _filters(area, issue)
    return con.execute(
        "SELECT median(hours_to_close) FROM fact_tickets WHERE is_fault"
        " AND closed_at IS NOT NULL"
        " AND CAST(closed_at AS DATE) BETWEEN ? AND ?" + extra,
        [start, end] + params,
    ).fetchone()[0]


def p90_hours_to_close(con, start, end, area=None, issue=None):
    """90th percentile of hours_to_close for fault tickets closed in the period."""
    extra, params = _filters(area, issue)
    return con.execute(
        "SELECT quantile_cont(hours_to_close, 0.9) FROM fact_tickets WHERE is_fault"
        " AND closed_at IS NOT NULL"
        " AND CAST(closed_at AS DATE) BETWEEN ? AND ?" + extra,
        [start, end] + params,
    ).fetchone()[0]


def open_backlog(con, day, area=None, issue=None):
    """Fault tickets created on or before `day` and not closed by the end of it."""
    extra, params = _filters(area, issue)
    return con.execute(
        "SELECT count(*) FROM fact_tickets WHERE is_fault"
        " AND CAST(created_at AS DATE) <= ?"
        " AND (closed_at IS NULL OR CAST(closed_at AS DATE) > ?)" + extra,
        [day, day] + params,
    ).fetchone()[0]


def share_closed_within_allowed(con, start, end, area=None, issue=None):
    """Share of closed fault tickets whose hours_to_close is within the hours allowed
    for their issue and customer type (HOME or BUSINESS).
    OPEN ASSUMPTIONS: UNKNOWN plan is excluded; BUSINESS_HRS is treated as a plain deadline.
    Returns a fraction between 0 and 1, or None if no ticket qualifies.
    """
    extra, params = _filters(area, issue)
    extra = extra.replace("area_name", "f.area_name").replace("issue_standard", "f.issue_standard")
    return con.execute(
        "SELECT avg(CASE WHEN f.hours_to_close <= CASE f.customer_type"
        " WHEN 'HOME' THEN d.home_hours_allowed ELSE d.business_hours_allowed END"
        " THEN 1.0 ELSE 0.0 END)"
        " FROM fact_tickets f JOIN dim_issue d ON d.issue_standard = f.issue_standard"
        " WHERE f.is_fault AND f.closed_at IS NOT NULL"
        " AND f.customer_type IN ('HOME','BUSINESS')"
        " AND CAST(f.closed_at AS DATE) BETWEEN ? AND ?" + extra,
        [start, end] + params,
    ).fetchone()[0]
