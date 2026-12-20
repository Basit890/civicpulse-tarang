
from pathlib import Path

import duckdb


DB = "data/warehouse.duckdb"


def build(db_path=None):
    """Build analytical warehouse tables."""

    database = Path(db_path or DB)

    if not database.is_file():
        raise FileNotFoundError(
            f"Database does not exist: {database}"
        )

    sql_files = sorted(Path("sql").glob("*.sql"))

    if not sql_files:
        raise FileNotFoundError(
            "No warehouse SQL files found."
        )

    con = duckdb.connect(str(database))

    try:
        con.execute("BEGIN")

        for sql_file in sql_files:
            con.execute(
                sql_file.read_text(encoding="utf-8")
            )
            print("ran", sql_file.name)

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.close()


if __name__ == "__main__":
    build()
