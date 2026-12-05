from pathlib import Path

import duckdb


def test_fmt_int_uses_thousands_separator():
    from report._helpers import fmt_int

    assert fmt_int(12345) == "12,345"
    assert fmt_int(7) == "7"


def test_fmt_pct_one_decimal():
    from report._helpers import fmt_pct

    assert fmt_pct(0.1234) == "12.3%"
    assert fmt_pct(1.0) == "100.0%"


def test_db_path_reads_env_and_falls_back(monkeypatch, tmp_path):
    from aire.paths import DB_PATH
    from report._helpers import db_path

    monkeypatch.delenv("AIRE_DUCKDB_PATH", raising=False)
    assert db_path() == DB_PATH
    monkeypatch.setenv("AIRE_DUCKDB_PATH", str(tmp_path / "x.duckdb"))
    assert db_path() == tmp_path / "x.duckdb"


def test_query_reads_database_read_only(monkeypatch, tmp_path: Path):
    from report._helpers import query

    path = tmp_path / "t.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("create table t as select 1 as a union all select 2")
    monkeypatch.setenv("AIRE_DUCKDB_PATH", str(path))
    df = query("select sum(a) as s from t")
    assert df["s"].iloc[0] == 3


def test_dbt_var_reads_numeric_var(tmp_path: Path):
    from report._helpers import dbt_var

    project = tmp_path / "dbt_project.yml"
    project.write_text(
        "vars:\n  spike_ratio: 5   # comment\n  coverage_pct: 75\n", encoding="utf-8"
    )
    assert dbt_var("spike_ratio", project) == 5
    assert dbt_var("coverage_pct", project) == 75
