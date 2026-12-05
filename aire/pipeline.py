"""Pipeline steps: ingest raw files, run dbt, render the report."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

from aire.download import Fetcher, ensure_file, http_fetch
from aire.load import load_raw
from aire.manifest import load_manifest
from aire.paths import DB_PATH, DBT_DIR, REPORT_DIR

QUARTO_INSTALL_URL = "https://quarto.org/docs/get-started/"


def ingest(manifest_path: Path, raw_dir: Path, db_path: Path, fetch: Fetcher = http_fetch) -> int:
    """Ensure every snapshot file is present and verified, then load it into DuckDB."""
    manifest = load_manifest(manifest_path)

    def announcing_fetch(url: str, dest: Path) -> None:
        print(f"  downloading {url}")
        fetch(url, dest)

    print(f"Ingesting {len(manifest.resources)} files...")
    paths = [
        ensure_file(entry, raw_dir, manifest.fallback_base_url, announcing_fetch)
        for entry in manifest.resources
    ]
    return load_raw(paths, db_path)


def run_dbt(db_path: Path, args: list[str]) -> None:
    """Run a dbt command against ``db_path``; raise RuntimeError if it fails.

    dbt runs in its own process so that it releases the DuckDB file when it ends;
    an in-process run keeps the file locked and blocks the Quarto render.
    """
    env = {**os.environ, "AIRE_DUCKDB_PATH": str(db_path)}
    print(f"dbt {' '.join(args)}...")
    cmd = [
        sys.executable,
        "-c",
        "from dbt.cli.main import cli; cli()",
        *args,
        "--project-dir",
        str(DBT_DIR),
        "--profiles-dir",
        str(DBT_DIR),
    ]
    if subprocess.run(cmd, env=env, check=False).returncode != 0:
        msg = f"dbt {' '.join(args)} failed"
        raise RuntimeError(msg)


def render_report() -> None:
    """Render the Quarto report using this interpreter and the main database."""
    if shutil.which("quarto") is None:
        msg = f"quarto was not found on PATH. Install Quarto: {QUARTO_INSTALL_URL}"
        raise RuntimeError(msg)
    print("Rendering report...")
    env = {
        **os.environ,
        "QUARTO_PYTHON": sys.executable,
        "AIRE_DUCKDB_PATH": str(DB_PATH),
    }
    subprocess.run(["quarto", "render", str(REPORT_DIR)], check=True, env=env)  # noqa: S607
