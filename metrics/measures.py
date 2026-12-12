"""All business measures, defined once. Nothing else in the repo calculates them.

Every function reads from the warehouse table fact_tickets (fault tickets only,
is_fault = TRUE) and takes an open DuckDB connection.
"""


def volume(con, start, end, area=None, issue=None):
    """Number of fault tickets opened between start and end (by created date)."""
    ...


def median_hours_to_close(con, start, end, area=None, issue=None):
    """Median of hours_to_close for fault tickets closed in the period."""
    ...


def p90_hours_to_close(con, start, end, area=None, issue=None):
    """90th percentile of hours_to_close for fault tickets closed in the period."""
    ...


def open_backlog(con, day, area=None, issue=None):
    """Fault tickets created on or before `day` and not closed by the end of it."""
    ...


def share_closed_within_allowed(con, start, end, area=None, issue=None):
    """Share of closed fault tickets whose hours_to_close is within the hours allowed
    for their issue and customer type (HOME or BUSINESS).
    OPEN ASSUMPTIONS: UNKNOWN plan is excluded; BUSINESS_HRS is treated as a plain deadline.
    """
    ...
