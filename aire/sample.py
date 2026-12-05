"""Extract a small, versioned slice of the raw table for CI."""

from datetime import date, datetime, time
from pathlib import Path

import duckdb

from aire.load import EXPECTED_COLUMNS

SAMPLE_START: date = date(2024, 1, 1)
SAMPLE_END: date = date(2024, 1, 4)  # exclusive


def _timestamp_text(d: date) -> str:
    return datetime.combine(d, time()).strftime("%Y-%m-%d %H:%M:%S")


def make_sample(db_path: Path, sample_path: Path, start: date, end: date) -> int:
    """Write raw.pm25_minute rows with fecha in [start, end) to sample_path; return the count.

    All stations are kept. Columns follow EXPECTED_COLUMNS; rows are ordered by
    fecha, estacion (then pm2_5 for a stable order). Output is UTF-8 CSV with LF.
    """
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    columns = ", ".join(EXPECTED_COLUMNS)
    target = str(sample_path).replace("'", "''")
    # fecha is VARCHAR in 'YYYY-MM-DD HH:MM:SS' form, so text comparison orders like time.
    query = f"""
        copy (
            select {columns}
            from raw.pm25_minute
            where fecha >= '{_timestamp_text(start)}' and fecha < '{_timestamp_text(end)}'
            order by fecha, estacion, pm2_5
        ) to '{target}' (format csv, header, delimiter ',', new_line '\\n')
    """
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        row = con.execute(query).fetchone()
    finally:
        con.close()
    assert row is not None
    return int(row[0])
