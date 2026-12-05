"""Absolute filesystem locations used across the pipeline."""

from pathlib import Path

REPO_ROOT: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = REPO_ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
DB_PATH: Path = DATA_DIR / "aire.duckdb"
CI_DB_PATH: Path = DATA_DIR / "ci.duckdb"
MANIFEST_PATH: Path = DATA_DIR / "manifest.json"
SAMPLE_PATH: Path = DATA_DIR / "sample" / "pm25_sample.csv"
DBT_DIR: Path = REPO_ROOT / "dbt"
REPORT_DIR: Path = REPO_ROOT / "report"
