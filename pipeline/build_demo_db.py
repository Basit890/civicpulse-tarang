"""Builds demo/demo.duckdb for public deployment.
Aggregate tables are copied as they are. fact_tickets is stripped to the columns
the measures need: no ticket ID, no customer hash, no source file or row."""
import os
import duckdb

SRC, OUT = "data/warehouse.duckdb", "demo/demo.duckdb"
FORBIDDEN = {"ticket_id", "cust_hash", "source_file", "source_row", "area_raw", "plan_raw", "via"}


def build():
    if os.path.exists(OUT):
        os.remove(OUT)
    con = duckdb.connect(OUT)
    con.execute(f"ATTACH '{SRC}' AS src (READ_ONLY)")
    for t in ("dim_area", "dim_issue", "dim_calendar", "daily_tickets", "daily_backlog"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
    con.execute("""CREATE TABLE fact_tickets AS
        SELECT created_at, closed_at, area_name, issue_standard, is_fault,
               customer_type, hours_to_close
        FROM src.fact_tickets""")
    con.execute("DETACH src")
    for tbl, col in con.execute(
        "SELECT table_name, column_name FROM information_schema.columns"
    ).fetchall():
        assert col.lower() not in FORBIDDEN, f"forbidden column {tbl}.{col}"
    print("demo db built:", con.execute("SELECT count(*) FROM fact_tickets").fetchone()[0], "rows")
    con.close()


if __name__ == "__main__":
    build()
