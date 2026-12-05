import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from aire import pipeline
from aire.paths import DBT_DIR


def _fake_run(
    captured: dict[str, object], returncode: int = 0
) -> Callable[..., subprocess.CompletedProcess[bytes]]:
    def fake(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        captured["cmd"] = cmd
        captured["env"] = kwargs.get("env")
        return subprocess.CompletedProcess(cmd, returncode)

    return fake


def test_run_dbt_launches_subprocess_with_db_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("AIRE_DUCKDB_PATH", raising=False)
    captured: dict[str, object] = {}
    monkeypatch.setattr(subprocess, "run", _fake_run(captured))
    db = tmp_path / "x.duckdb"

    pipeline.run_dbt(db, ["build"])

    cmd = captured["cmd"]
    assert isinstance(cmd, list)
    assert cmd[0] == sys.executable
    assert "build" in cmd
    assert cmd[cmd.index("--project-dir") + 1] == str(DBT_DIR)
    assert cmd[cmd.index("--profiles-dir") + 1] == str(DBT_DIR)
    env = captured["env"]
    assert isinstance(env, dict)
    assert env["AIRE_DUCKDB_PATH"] == str(db)
    assert "AIRE_DUCKDB_PATH" not in os.environ


def test_run_dbt_raises_on_nonzero_exit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(subprocess, "run", _fake_run({}, returncode=2))
    with pytest.raises(RuntimeError, match="dbt build failed"):
        pipeline.run_dbt(tmp_path / "x.duckdb", ["build"])
