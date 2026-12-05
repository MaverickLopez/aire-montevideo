"""Load the raw station CSVs into DuckDB without interpreting any value."""

from collections.abc import Sequence
from pathlib import Path

import duckdb

EXPECTED_COLUMNS: tuple[str, ...] = ("fecha", "pm2_5", "estacion", "longitud", "latitud")


class UnexpectedSchemaError(Exception):
    """A CSV header differs from EXPECTED_COLUMNS."""


def _read_header(path: Path) -> list[str]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        first_line = handle.readline()
    return first_line.rstrip("\r\n").split(",")


def _check_headers(csv_paths: Sequence[Path]) -> None:
    for path in csv_paths:
        header = _read_header(path)
        if tuple(header) != EXPECTED_COLUMNS:
            raise UnexpectedSchemaError(
                f"{path.name}: expected header {','.join(EXPECTED_COLUMNS)!r}, "
                f"found {','.join(header)!r}"
            )


def load_raw(csv_paths: Sequence[Path], db_path: Path) -> int:
    """Replace raw.pm25_minute with the rows of csv_paths; return the row count.

    Every column is stored as VARCHAR, plus source_file (the file's base name).
    All headers are checked before the database is opened.
    """
    if not csv_paths:
        raise ValueError("csv_paths must not be empty")
    _check_headers(csv_paths)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    files = [str(path) for path in csv_paths]
    con = duckdb.connect(str(db_path))
    try:
        con.execute("create schema if not exists raw")
        con.execute(
            """
            create or replace table raw.pm25_minute as
            select
                fecha::varchar as fecha,
                pm2_5::varchar as pm2_5,
                estacion::varchar as estacion,
                longitud::varchar as longitud,
                latitud::varchar as latitud,
                parse_filename(filename)::varchar as source_file
            from read_csv(
                ?,
                header = true,
                all_varchar = true,
                filename = true,
                delim = ',',
                union_by_name = false
            )
            """,
            [files],
        )
        row = con.execute("select count(*) from raw.pm25_minute").fetchone()
    finally:
        con.close()
    assert row is not None
    return int(row[0])
