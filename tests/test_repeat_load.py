import csv
import hashlib
import duckdb
import pipeline.load as load


def test_shared_database(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "TB_tickets_targets.csv").write_text("ISSUE\nNO INTERNET\n")
    fields = ["TICKET_ID", "CREATED", "CLOSED", "ISSUE", "AREA", "STATE", "VIA", "CUST_ID", "PLAN", "CUST_NAME", "PHONE"]
    row = ["T1", "01-11-2025 10:00", "", "NO INTERNET", "A", "OPEN", "CALL", "C123", "P", "Synthetic", "000"]
    bad = row.copy()
    bad[0], bad[1] = "T2", ""
    with (raw / "TB_tickets_2025_11.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        writer.writerows([row, bad, row])
    load.load_month("2025_11")
    load.load_month("2025_11")
    with duckdb.connect(load.DB) as con:
        assert con.execute("SELECT count(*) FROM raw_tickets").fetchone() == (3,)
        assert con.execute("SELECT CUST_HASH, source_row FROM loaded").fetchall() == [(hashlib.sha256(b"C123").hexdigest(), 1)]
        assert con.execute("SELECT reason_code, source_row FROM rejects ORDER BY source_row").fetchall() == [("MISSING_CREATED", 2), ("DUPLICATE_RECORD", 3)]
        assert con.execute("SELECT rows_read, rows_loaded, rows_set_aside FROM run_log").fetchall() == [(3, 1, 2), (3, 1, 2)]
        for table in ("raw_tickets", "loaded", "rejects"):
            columns = {r[1] for r in con.execute(f"PRAGMA table_info('{table}')").fetchall()}
            assert not {"CUST_ID", "CUST_NAME", "PHONE"} & columns
