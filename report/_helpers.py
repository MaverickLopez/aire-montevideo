"""Small helpers shared by the report: database access and number formatting."""

import os
import re
from pathlib import Path

import duckdb
import pandas as pd

from aire.paths import DB_PATH, DBT_DIR


def db_path() -> Path:
    """Database the report reads: $AIRE_DUCKDB_PATH if set, else the main database."""
    env = os.environ.get("AIRE_DUCKDB_PATH")
    return Path(env) if env else DB_PATH


def query(sql: str) -> pd.DataFrame:
    """Run ``sql`` on the report database (read-only) and return a DataFrame."""
    with duckdb.connect(str(db_path()), read_only=True) as con:
        return con.sql(sql).df()


def dbt_var(name: str, project_file: Path = DBT_DIR / "dbt_project.yml") -> float:
    """Read a numeric ``vars:`` entry from dbt_project.yml, so rule values are not retyped."""
    text = project_file.read_text(encoding="utf-8")
    match = re.search(rf"^\s+{re.escape(name)}:\s*(-?[0-9.]+)", text, flags=re.MULTILINE)
    if match is None:
        msg = f"dbt var {name!r} not found in {project_file}"
        raise KeyError(msg)
    value = float(match.group(1))
    return int(value) if value.is_integer() else value


def fmt_int(n: int) -> str:
    """Integer with an English thousands separator: 12345 -> '12,345'."""
    return f"{int(n):,}"


def fmt_pct(x: float) -> str:
    """Fraction as a percentage with one decimal: 0.1234 -> '12.3%'."""
    return f"{x:.1%}"
