import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from aire import ckan
from aire.manifest import load_manifest, sha256_file
from aire.snapshot import RELEASE_URL_TEMPLATE, take_snapshot

FIXTURE = Path(__file__).parent / "fixtures" / "package_show.json"
CUTOFF = date(2026, 12, 5)


def _package() -> dict[str, Any]:
    package: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return package


def _fake_fetch(url: str, dest: Path) -> None:
    dest.write_bytes(f"bytes of {url}".encode())


def test_take_snapshot_writes_manifest_with_checksums(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    manifest_path = tmp_path / "manifest.json"

    manifest = take_snapshot(raw_dir, manifest_path, CUTOFF, _package(), _fake_fetch)

    assert manifest.package_id == ckan.PACKAGE_ID
    assert manifest.cutoff == CUTOFF
    assert manifest.fallback_base_url == RELEASE_URL_TEMPLATE.format(cutoff="2026-12-05")
    assert manifest.fallback_base_url.endswith("/snapshot-2026-12-05/")
    assert len(manifest.resources) == 2
    for entry in manifest.resources:
        path = raw_dir / entry.filename
        assert entry.sha256 == sha256_file(path)
        assert entry.size_bytes == path.stat().st_size
        assert path.read_bytes() == f"bytes of {entry.url}".encode()
    assert not list(raw_dir.glob("*.part"))
    assert load_manifest(manifest_path) == manifest


def test_take_snapshot_redownloads_cached_files(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    first = ckan.parse_csv_resources(_package())[0]
    (raw_dir / first.filename).write_bytes(b"stale")

    manifest = take_snapshot(raw_dir, tmp_path / "m.json", CUTOFF, _package(), _fake_fetch)

    assert (raw_dir / first.filename).read_bytes() == f"bytes of {first.url}".encode()
    assert manifest.resources[0].size_bytes != len(b"stale")


def test_take_snapshot_rejects_duplicate_filenames(tmp_path: Path) -> None:
    package = _package()
    resources = package["result"]["resources"]
    csvs = [r for r in resources if r.get("format") == "CSV"]
    csvs[1]["url"] = csvs[0]["url"]
    calls: list[str] = []

    def fetch(url: str, dest: Path) -> None:
        calls.append(url)

    with pytest.raises(ValueError, match="Duplicate"):
        take_snapshot(tmp_path / "raw", tmp_path / "m.json", CUTOFF, package, fetch)
    assert calls == []


def test_take_snapshot_rejects_unsafe_filename(tmp_path: Path) -> None:
    package = _package()
    csv = next(r for r in package["result"]["resources"] if r.get("format") == "CSV")
    csv["url"] = "https://example.org/files/"
    calls: list[str] = []

    def fetch(url: str, dest: Path) -> None:
        calls.append(url)

    with pytest.raises(ValueError, match="Unsafe"):
        take_snapshot(tmp_path / "raw", tmp_path / "m.json", CUTOFF, package, fetch)
    assert calls == []
