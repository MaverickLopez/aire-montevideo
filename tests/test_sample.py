from datetime import date
from pathlib import Path

from aire.load import EXPECTED_COLUMNS, load_raw
from aire.sample import SAMPLE_END, SAMPLE_START, make_sample

HEADER = ",".join(EXPECTED_COLUMNS)


def _db(tmp_path: Path) -> Path:
    csv = tmp_path / "raw.csv"
    lines = [
        HEADER,
        "2023-12-31 23:59:00,5,Tres Cruces,-56.164671,-34.894293",
        "2024-01-02 00:00:00,7,Tres Cruces,-56.164671,-34.894293",
        "2024-01-01 00:01:00,,Curva de Maroñas,-56.133249,-34.85896",
        "2024-01-01 00:00:00,12,Tres Cruces,-56.164671,-34.894293",
        "2024-01-01 00:00:00,122,Curva de Maroñas,-56.133249,-34.85896",
        "2024-01-03 23:59:00,9,Curva de Maroñas,-56.133249,-34.85896",
        "2024-01-04 00:00:00,8,Curva de Maroñas,-56.133249,-34.85896",
    ]
    csv.write_text("\n".join(lines) + "\n", encoding="utf-8")
    db = tmp_path / "x.duckdb"
    load_raw([csv], db)
    return db


def test_exports_only_rows_in_range_sorted_with_exact_header(tmp_path: Path) -> None:
    db = _db(tmp_path)
    out = tmp_path / "nested" / "sample.csv"

    n = make_sample(db, out, date(2024, 1, 1), date(2024, 1, 4))

    assert n == 5
    raw = out.read_bytes()
    assert b"\r" not in raw
    assert raw.decode("utf-8").split("\n") == [
        HEADER,
        "2024-01-01 00:00:00,122,Curva de Maroñas,-56.133249,-34.85896",
        "2024-01-01 00:00:00,12,Tres Cruces,-56.164671,-34.894293",
        "2024-01-01 00:01:00,,Curva de Maroñas,-56.133249,-34.85896",
        "2024-01-02 00:00:00,7,Tres Cruces,-56.164671,-34.894293",
        "2024-01-03 23:59:00,9,Curva de Maroñas,-56.133249,-34.85896",
        "",
    ]


def test_sample_window_constants() -> None:
    assert date(2024, 1, 1) == SAMPLE_START
    assert date(2024, 1, 4) == SAMPLE_END
