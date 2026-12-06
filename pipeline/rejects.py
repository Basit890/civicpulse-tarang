def create_rejects_table(con):
    con.execute("""
        CREATE TABLE IF NOT EXISTS rejects (
            ticket_id VARCHAR,
            reason_code VARCHAR NOT NULL,
            source_file VARCHAR NOT NULL,
            source_row INTEGER,
            created_raw VARCHAR
        )
    """)


def insert_reject(con, row, reason, source_file, source_row):
    con.execute("""
        INSERT INTO rejects VALUES (?, ?, ?, ?, ?)
    """, [
        row.get("TICKET_ID"),
        reason,
        source_file,
        source_row,
        row.get("CREATED")
    ])
