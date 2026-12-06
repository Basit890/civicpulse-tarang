import duckdb
import pipeline.load as load


def test_loading_a_month_twice_changes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(load, "DB", str(tmp_path / "test.duckdb"))

    load.load_month("2025_11")
    load.load_month("2025_11")

    con = duckdb.connect(str(tmp_path / "test.duckdb"))
    rows = con.execute("SELECT count(*) FROM raw_tickets").fetchone()[0]
    logs = con.execute("SELECT count(*) FROM run_log").fetchone()[0]
    read, loaded, aside = con.execute(
        "SELECT rows_read, rows_loaded, rows_set_aside FROM run_log LIMIT 1"
    ).fetchone()

    assert rows == loaded          # the table holds one copy, not two
    assert logs == 2               # the log records both runs
    assert read == loaded + aside  # rows read = loaded + set aside
