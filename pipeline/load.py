import sys
import duckdb

DB = "data/warehouse.duckdb"


def load_month(month):
    path = f"data/raw/TB_tickets_{month}.csv"
    con = duckdb.connect(DB)

    con.execute("""
        CREATE TABLE IF NOT EXISTS raw_tickets (
            load_month VARCHAR, TICKET_ID VARCHAR, CREATED VARCHAR,
            CLOSED VARCHAR, ISSUE VARCHAR, AREA VARCHAR, STATE VARCHAR,
            VIA VARCHAR, CUST_HASH VARCHAR, PLAN VARCHAR)
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS run_log (
            run_at TIMESTAMP, load_month VARCHAR, file VARCHAR,
            rows_read BIGINT, rows_loaded BIGINT, rows_set_aside BIGINT)
    """)

    rows_read = con.execute(
        "SELECT count(*) FROM read_csv(?, all_varchar=true)", [path]
    ).fetchone()[0]

    con.execute("BEGIN")
    # Replace this month's earlier load, so loading twice changes nothing
    con.execute("DELETE FROM raw_tickets WHERE load_month = ?", [month])
    # CUST_NAME and PHONE are left out on purpose; CUST_ID is hashed
    con.execute("""
        INSERT INTO raw_tickets
        SELECT ?, TICKET_ID, CREATED, CLOSED, ISSUE, AREA, STATE, VIA,
               sha256(CUST_ID), PLAN
        FROM read_csv(?, all_varchar=true)
    """, [month, path])
    rows_loaded = con.execute(
        "SELECT count(*) FROM raw_tickets WHERE load_month = ?", [month]
    ).fetchone()[0]
    rows_set_aside = 0  # the Checks step will fill this in later

    assert rows_read == rows_loaded + rows_set_aside, "row counts do not match"
    con.execute(
        "INSERT INTO run_log VALUES (now(), ?, ?, ?, ?, ?)",
        [month, path, rows_read, rows_loaded, rows_set_aside],
    )
    con.execute("COMMIT")

    print(f"{month}: read={rows_read} loaded={rows_loaded} set_aside={rows_set_aside}")
    con.close()


if __name__ == "__main__":
    load_month(sys.argv[1])


def load_all():
    import glob
    months = sorted(
        f[-11:-4] for f in glob.glob("data/raw/TB_tickets_20*.csv")
    )
    for m in months:
        load_month(m)
    print(f"loaded {len(months)} months")
