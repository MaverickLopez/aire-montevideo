def test_paths_are_inside_repo():
    from aire import paths

    assert (paths.REPO_ROOT / "pyproject.toml").exists()
    assert paths.DB_PATH == paths.REPO_ROOT / "data" / "aire.duckdb"
    assert paths.MANIFEST_PATH == paths.REPO_ROOT / "data" / "manifest.json"
    assert paths.DBT_DIR.name == "dbt"
