"""Command line entry point: ``python -m aire <command>``."""

import argparse
import subprocess
import sys
from datetime import date

from aire import pipeline
from aire.ckan import fetch_package
from aire.download import SnapshotMismatchError
from aire.load import UnexpectedSchemaError, load_raw
from aire.paths import CI_DB_PATH, DB_PATH, MANIFEST_PATH, RAW_DIR, SAMPLE_PATH
from aire.sample import SAMPLE_END, SAMPLE_START, make_sample
from aire.snapshot import take_snapshot


def _run(args: argparse.Namespace) -> None:
    rows = pipeline.ingest(MANIFEST_PATH, RAW_DIR, DB_PATH)
    print(f"Loaded {rows} rows.")
    pipeline.run_dbt(DB_PATH, ["seed"])
    pipeline.run_dbt(DB_PATH, ["build"])
    if not args.skip_report:
        pipeline.render_report()


def _snapshot(_args: argparse.Namespace) -> None:
    cutoff = date.today()
    print("Taking a new snapshot...")
    take_snapshot(RAW_DIR, MANIFEST_PATH, cutoff, fetch_package())
    tag = f"snapshot-{cutoff.isoformat()}"
    print(
        f"Snapshot written to data/raw/ and data/manifest.json. Manual steps left:\n"
        f"  1. Create the GitHub Release {tag} and upload the CSVs from data/raw/:\n"
        f"       gh release create {tag} data/raw/*.csv\n"
        f"  2. Update the README with the new cutoff date.\n"
        f"  3. Update the portfolio case page."
    )


def _make_sample(_args: argparse.Namespace) -> None:
    rows = make_sample(DB_PATH, SAMPLE_PATH, SAMPLE_START, SAMPLE_END)
    print(f"Wrote {rows} rows to {SAMPLE_PATH}.")


def _check_sample(_args: argparse.Namespace) -> None:
    load_raw([SAMPLE_PATH], CI_DB_PATH)
    pipeline.run_dbt(CI_DB_PATH, ["seed"])
    pipeline.run_dbt(CI_DB_PATH, ["build"])


def main(argv: list[str] | None = None) -> int:
    """Run the CLI; return the process exit code."""
    parser = argparse.ArgumentParser(prog="aire", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="ingest, dbt seed + build, render the report")
    run.add_argument("--skip-report", action="store_true", help="do not render the report")
    run.set_defaults(func=_run)
    sub.add_parser("snapshot", help="take a new snapshot of the catalog").set_defaults(
        func=_snapshot
    )
    sub.add_parser("make-sample", help="extract the CI sample from the database").set_defaults(
        func=_make_sample
    )
    sub.add_parser("check-sample", help="build the dbt project on the CI sample").set_defaults(
        func=_check_sample
    )
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (
        SnapshotMismatchError,
        UnexpectedSchemaError,
        RuntimeError,
        subprocess.CalledProcessError,
    ) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    return 0
