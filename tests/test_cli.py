from pathlib import Path

import pytest

from aire import cli, pipeline
from aire.download import SnapshotMismatchError


def test_run_skip_report_calls_steps_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake_ingest(manifest_path: Path, raw_dir: Path, db_path: Path) -> int:
        calls.append("ingest")
        return 3

    def fake_dbt(db_path: Path, args: list[str]) -> None:
        calls.append(args[0])

    monkeypatch.setattr(pipeline, "ingest", fake_ingest)
    monkeypatch.setattr(pipeline, "run_dbt", fake_dbt)
    monkeypatch.setattr(pipeline, "render_report", lambda: calls.append("report"))

    assert cli.main(["run", "--skip-report"]) == 0
    assert calls == ["ingest", "seed", "build"]


def test_run_renders_report_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(pipeline, "ingest", lambda *_a, **_k: 1)
    monkeypatch.setattr(pipeline, "run_dbt", lambda _db, args: calls.append(args[0]))
    monkeypatch.setattr(pipeline, "render_report", lambda: calls.append("report"))

    assert cli.main(["run"]) == 0
    assert calls == ["seed", "build", "report"]


def test_snapshot_prints_manual_steps(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "fetch_package", lambda: {})
    monkeypatch.setattr(cli, "take_snapshot", lambda *_a, **_k: None)

    assert cli.main(["snapshot"]) == 0
    out = capsys.readouterr().out
    assert "snapshot-" in out
    assert "data/raw" in out


def test_snapshot_mismatch_returns_1_with_message_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(*_a: object, **_k: object) -> int:
        msg = "checksum mismatch for x.csv"
        raise SnapshotMismatchError(msg)

    monkeypatch.setattr(pipeline, "ingest", boom)

    assert cli.main(["run", "--skip-report"]) == 1
    assert "checksum mismatch for x.csv" in capsys.readouterr().err


def test_dbt_failure_returns_1(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(_db: Path, args: list[str]) -> None:
        msg = f"dbt {args[0]} failed"
        raise RuntimeError(msg)

    monkeypatch.setattr(pipeline, "ingest", lambda *_a, **_k: 1)
    monkeypatch.setattr(pipeline, "run_dbt", fail)

    assert cli.main(["run", "--skip-report"]) == 1
    assert "dbt seed failed" in capsys.readouterr().err


def test_check_sample_uses_ci_db(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, Path]] = []
    monkeypatch.setattr(cli, "load_raw", lambda _paths, db: seen.append(("load", db)) or 1)
    monkeypatch.setattr(pipeline, "run_dbt", lambda db, args: seen.append((args[0], db)))

    assert cli.main(["check-sample"]) == 0
    assert [name for name, _ in seen] == ["load", "seed", "build"]
    assert {db for _, db in seen} == {cli.CI_DB_PATH}
