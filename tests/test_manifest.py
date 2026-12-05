from datetime import date
from pathlib import Path

from aire.manifest import Manifest, ManifestEntry, load_manifest, save_manifest, sha256_file


def test_manifest_roundtrip(tmp_path: Path) -> None:
    m = Manifest(
        "pkg",
        date(2026, 12, 5),
        "https://example.test/dl/",
        (ManifestEntry("a", "A", "u", "a.csv", "ab" * 32, 3),),
    )
    save_manifest(m, tmp_path / "m.json")
    assert load_manifest(tmp_path / "m.json") == m


def test_sha256_file_known_value(tmp_path: Path) -> None:
    p = tmp_path / "x"
    p.write_bytes(b"abc")
    assert sha256_file(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
