from pathlib import Path

import duckdb
import pytest

from aire.load import EXPECTED_COLUMNS, UnexpectedSchemaError, load_raw

HEADER = ",".join(EXPECTED_COLUMNS)


def _write(path: Path, *lines: str, header: str = HEADER) -> Path:
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return path


def _two_files(tmp_path: Path) -> tuple[Path, Path]:
    a = _write(
        tmp_path / "a.csv",
        "2024-01-01 00:00:00,122,Curva de Maroñas,-56.133249,-34.85896",
        "2024-01-01 00:01:00,,Curva de Maroñas,-56.133249,-34.85896",
    )
    b = _write(
        tmp_path / "b.csv",
        "2024-01-01 00:00:00,8,Colón,-56.2,-34.8",
        "2024-01-01 00:01:00,9,Colón,-56.2,-34.8",
        "2024-01-01 00:02:00,10,Colón,-56.2,-34.8",
    )
    return a, b


def test_loads_all_rows_as_text_with_source_file(tmp_path: Path) -> None:
    a, b = _two_files(tmp_path)
    db = tmp_path / "out" / "x.duckdb"

    assert load_raw([a, b], db) == 5

    con = duckdb.connect(str(db))
    try:
        rows = con.sql(
            "select estacion, pm2_5, source_file from raw.pm25_minute order by all"
        ).fetchall()
        types = {
            r[0]: r[1]
            for r in con.sql(
                "select column_name, data_type from information_schema.columns "
                "where table_schema = 'raw' and table_name = 'pm25_minute'"
            ).fetchall()
        }
    finally:
        con.close()
    assert len(rows) == 5
    # DuckDB loads the empty pm2_5 field as NULL (not '') with all_varchar.
    assert ("Curva de Maroñas", None, "a.csv") in rows
    assert ("Colón", "8", "b.csv") in rows
    assert set(types) == {*EXPECTED_COLUMNS, "source_file"}
    assert set(types.values()) == {"VARCHAR"}


def test_reload_replaces_instead_of_appending(tmp_path: Path) -> None:
    a, b = _two_files(tmp_path)
    db = tmp_path / "x.duckdb"

    assert load_raw([a, b], db) == 5
    assert load_raw([a, b], db) == 5

    con = duckdb.connect(str(db))
    try:
        assert con.execute("select count(*) from raw.pm25_minute").fetchone() == (5,)
    finally:
        con.close()


def test_unexpected_header_raises_without_touching_db(tmp_path: Path) -> None:
    a, _ = _two_files(tmp_path)
    b = _write(
        tmp_path / "b.csv",
        "2024-01-01 00:00:00,Colón,8,-56.2,-34.8",
        header="fecha,estacion,pm2_5,longitud,latitud",
    )
    db = tmp_path / "x.duckdb"

    with pytest.raises(UnexpectedSchemaError, match="b.csv"):
        load_raw([a, b], db)
    assert not db.exists()


def test_bom_header_is_tolerated(tmp_path: Path) -> None:
    a = tmp_path / "a.csv"
    a.write_bytes(b"\xef\xbb\xbf" + HEADER.encode() + b"\n2024-01-01 00:00:00,1,E,-56,-34\n")
    assert load_raw([a], tmp_path / "x.duckdb") == 1


def test_empty_path_list_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="csv_paths"):
        load_raw([], tmp_path / "x.duckdb")
