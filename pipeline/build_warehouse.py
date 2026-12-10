from pathlib import Path
import duckdb

DB = "data/warehouse.duckdb"


def build():
    con = duckdb.connect(DB)
    for sql_file in sorted(Path("sql").glob("*.sql")):
        con.execute(sql_file.read_text())
        print("ran", sql_file.name)
    con.close()


if __name__ == "__main__":
    build()
