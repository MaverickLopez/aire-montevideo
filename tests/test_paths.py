def test_paths_are_inside_repo():
    from aire import paths

    assert (paths.REPO_ROOT / "pyproject.toml").exists()
    assert paths.DB_PATH == paths.REPO_ROOT / "data" / "aire.duckdb"
    assert paths.MANIFEST_PATH == paths.REPO_ROOT / "data" / "manifest.json"
    assert paths.DBT_DIR.name == "dbt"
    assert paths.SAMPLE_PATH == paths.REPO_ROOT / "data" / "sample" / "pm25_sample.csv"
    assert paths.CI_DB_PATH == paths.REPO_ROOT / "data" / "ci.duckdb"
    assert paths.RAW_DIR == paths.REPO_ROOT / "data" / "raw"
    assert paths.REPORT_DIR == paths.REPO_ROOT / "report"
