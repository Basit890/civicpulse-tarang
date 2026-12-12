import duckdb

ALIASES = {
    "ALWAYE": "ALUVA", "Aluva": "ALUVA",
    "EDAPALLY": "EDAPPALLY", "Edappally": "EDAPPALLY",
    "KKD": "KAKKANAD", "Kakkanad": "KAKKANAD",
}


def test_area_alias_rules():
    con = duckdb.connect(":memory:")
    sql = open("sql/00_area_alias.sql").read()
    con.execute(sql)
    got = dict(con.execute("SELECT raw_area, standard_area FROM area_alias").fetchall())
    assert got == ALIASES
    assert "Kakkanad East" not in got
