# Air quality in Montevideo (PM2.5)

How many days a year does PM2.5 in Montevideo exceed the WHO guideline, at which stations, and at which hours of the day?

A reproducible pipeline (Python, DuckDB, dbt, Quarto) that downloads a fixed snapshot of the city's open PM2.5 data, checks it, builds documented tables and renders a report.

**Report:** https://mavericklopez.github.io/aire-montevideo/ (live once the report is published to GitHub Pages)

## Results

Data snapshot taken on 5 December 2026, covering 1 January 2024 to 3 December 2026 from 4 stations. Readings are every 60 or 120 seconds. 2024 and 2025 are complete years; **2026 is partial** (data to 3 December) and is not compared with complete years.

A day is valid when at least 18 of its 24 hours have enough readings. Days without enough readings count neither as above nor below the guideline; gaps are never filled. Counts below are days above the WHO 2021 24-hour guideline (15 µg/m³, strictly greater) out of valid days.

| Station | 2024 | 2025 | 2026 (partial) |
|---|---|---|---|
| Curva de Maroñas | 81 of 336 | 81 of 340 | 68 of 276 |
| Museo Romántico | 26 of 346 | 55 of 321 | 50 of 335 |
| Tres Cruces | 61 of 346 | 10 of 142 | no valid days |

- Colón has no valid day (2,770 rows, all with empty values, between 29 and 31 July 2025), so the answer rests on the other three stations.
- The data for Tres Cruces ends on 29 May 2025, so its 2025 count covers only part of the year.
- Of the 5 valid annual means (8.0 to 14.0 µg/m³), 5 are above the WHO annual guideline of 5 µg/m³.
- For Uruguay's standard (Decreto 135/021), the report counts valid days above its 24-hour value (25 µg/m³) and above the 38 µg/m³ quoted in its tolerance column, and compares annual means with its annual value (15 µg/m³): 0 of the 5 valid annual means are above it. These are counts of days and means above the values; the report does not state compliance and does not interpret the decree's tolerance.
- The report also covers data quality, a sensitivity check of the coverage rule (50 %, 75 %, 90 %), a station map and hour-by-weekday profiles. It draws no health conclusions.

The figures are copied from the report; each one comes from a query on the dbt marts.

## Requirements

- Python 3.14
- Quarto 1.11.9 (the version the report was built with; other versions are untested). Install from https://quarto.org/docs/get-started/. Quarto is needed only for the report; `python -m aire run --skip-report` works without it.
- About 170 MB of disk for the downloaded CSVs, plus the DuckDB file.

## How to run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m aire run
```

On Windows with the Python launcher, create the environment with `py -3.14 -m venv .venv`.

`python -m aire run` does four things:

1. Downloads the snapshot files into `data/raw/` and checks each one (see below).
2. Loads them into `data/aire.duckdb`.
3. Runs `dbt seed` and `dbt build` (models and tests).
4. Renders the report to `report/_site/index.html`. It sets `QUARTO_PYTHON` to the current interpreter and `AIRE_DUCKDB_PATH` to the database, so you do not need to set either.

Use `python -m aire run --skip-report` to stop after dbt. Checks run with `ruff check .`, `mypy` and `pytest -q`; CI also runs `python -m aire check-sample`, a dbt build on a small versioned sample (`data/sample/`) that needs no network.

## The data snapshot

The catalog data changes over time, so the analysis uses a fixed snapshot. `data/manifest.json` lists each file with its source URL, size and SHA-256 hash, and the cutoff date (2026-12-05).

For each file, `ensure_file` (in `aire/download.py`):

1. Uses the copy in `data/raw/` if its SHA-256 matches the manifest.
2. Otherwise downloads it from the catalog and checks the hash.
3. If the catalog file is gone or its hash differs (the data was updated), downloads it from the GitHub Release [`snapshot-2026-12-05`](https://github.com/MaverickLopez/aire-montevideo/releases/tag/snapshot-2026-12-05) and checks the hash again.

A file is kept under its final name only if the hash matches. If no source matches, the run stops with an error.

### Refreshing the snapshot

```bash
python -m aire snapshot
```

This downloads the current catalog files, rewrites `data/raw/` and `data/manifest.json` with today's date as the cutoff, and prints the manual steps left:

1. Create the GitHub Release `snapshot-<date>` and upload the CSVs from `data/raw/` (`gh release create snapshot-<date> data/raw/*.csv`).
2. Update this README with the new cutoff date and figures.
3. Update the portfolio case page.

## Table documentation (dbt docs)

From the repository root, with the virtual environment active (set `AIRE_DUCKDB_PATH` to the database built by `python -m aire run`):

```bash
export AIRE_DUCKDB_PATH="$PWD/data/aire.duckdb"                  # PowerShell: $env:AIRE_DUCKDB_PATH = "$PWD\data\aire.duckdb"
dbt docs generate --project-dir dbt --profiles-dir dbt
dbt docs serve --project-dir dbt --profiles-dir dbt
```

`dbt docs serve` opens the model documentation and lineage graph in the browser.

## Repository structure

| Path | Contents |
|---|---|
| `aire/` | Python package: catalog access, download and verification, DuckDB load, pipeline steps, CLI |
| `dbt/` | dbt project: staging, intermediate and mart models, seeds (guideline values, station cadence, coverage thresholds), tests |
| `report/` | Quarto report (`index.qmd`) and its helpers |
| `data/manifest.json` | The snapshot: files, hashes, cutoff, fallback URL |
| `data/sample/` | Small versioned sample used by CI |
| `data/raw/`, `data/*.duckdb` | Downloaded and generated; not versioned |
| `tests/` | pytest tests for the Python package and report helpers |
| `docs/` | Notes on the source data (`data-profile.md`) and the design spec and implementation plan under `docs/superpowers/` (written in Spanish) |

## Data attribution

The data is the dataset [Datos por estación PM 2.5](https://catalogodatos.gub.uy/dataset/intendencia-montevideo-datos-por-estacion-pm-2-5), published by the Intendencia de Montevideo on the Catálogo Nacional de Datos Abiertos, under the Licencia de Datos Abiertos de Uruguay (Decreto 54/2017). The snapshot files are redistributed unmodified in the GitHub Release.

## License

The code is released under the MIT License (see `LICENSE`). The data keeps its own license, stated above.
