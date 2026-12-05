import hashlib
from pathlib import Path

import pytest

from aire.download import SnapshotMismatchError, ensure_file
from aire.manifest import ManifestEntry

GOOD = b"fecha,pm2_5,estacion,longitud,latitud\n"
BASE = "https://example.test/dl/"


def _entry(content: bytes = GOOD, filename: str = "data.csv") -> ManifestEntry:
    return ManifestEntry(
        id="r1",
        name="data",
        url="https://catalog.test/" + filename,
        filename=filename,
        sha256=hashlib.sha256(content).hexdigest(),
        size_bytes=len(content),
    )


class FakeFetcher:
    """Maps URL -> bytes (or an exception to raise) and records calls."""

    def __init__(self, responses: dict[str, bytes | Exception]) -> None:
        self.responses = responses
        self.calls: list[str] = []

    def __call__(self, url: str, dest: Path) -> None:
        self.calls.append(url)
        response = self.responses[url]
        if isinstance(response, Exception):
            raise response
        dest.write_bytes(response)


def test_cached_valid_file_is_not_downloaded(tmp_path: Path) -> None:
    entry = _entry()
    (tmp_path / entry.filename).write_bytes(GOOD)
    fetch = FakeFetcher({})
    path = ensure_file(entry, tmp_path, BASE, fetch)
    assert path == tmp_path / entry.filename
    assert fetch.calls == []


def test_catalog_match_is_used(tmp_path: Path) -> None:
    entry = _entry()
    fetch = FakeFetcher({entry.url: GOOD})
    path = ensure_file(entry, tmp_path, BASE, fetch)
    assert fetch.calls == [entry.url]
    assert path.read_bytes() == GOOD
    assert [p.name for p in tmp_path.iterdir()] == [entry.filename]


def test_stale_cached_file_is_replaced(tmp_path: Path) -> None:
    entry = _entry()
    (tmp_path / entry.filename).write_bytes(b"corrupt")
    fetch = FakeFetcher({entry.url: GOOD})
    path = ensure_file(entry, tmp_path, BASE, fetch)
    assert path.read_bytes() == GOOD


def test_falls_back_to_release_when_catalog_changed(tmp_path: Path) -> None:
    entry = _entry()
    fetch = FakeFetcher({entry.url: b"changed upstream", BASE + entry.filename: GOOD})
    path = ensure_file(entry, tmp_path, BASE, fetch)
    assert fetch.calls == [entry.url, BASE + entry.filename]
    assert path.read_bytes() == GOOD
    assert [p.name for p in tmp_path.iterdir()] == [entry.filename]


def test_network_error_on_catalog_uses_fallback(tmp_path: Path) -> None:
    entry = _entry()
    fetch = FakeFetcher({entry.url: OSError("boom"), BASE + entry.filename: GOOD})
    path = ensure_file(entry, tmp_path, BASE, fetch)
    assert fetch.calls == [entry.url, BASE + entry.filename]
    assert path.read_bytes() == GOOD


def test_mismatch_never_left_in_cache(tmp_path: Path) -> None:
    entry = _entry()
    raw_dir = tmp_path / "raw"
    fetch = FakeFetcher({entry.url: b"bad one", BASE + entry.filename: b"bad two"})
    with pytest.raises(SnapshotMismatchError, match="aire snapshot") as info:
        ensure_file(entry, raw_dir, BASE, fetch)
    message = str(info.value)
    assert entry.filename in message
    assert entry.sha256 in message
    assert hashlib.sha256(b"bad one").hexdigest() in message
    assert hashlib.sha256(b"bad two").hexdigest() in message
    assert list(raw_dir.iterdir()) == []


def test_fallback_network_error_is_chained_and_cleaned(tmp_path: Path) -> None:
    entry = _entry()
    err = OSError("down")
    fetch = FakeFetcher({entry.url: b"bad", BASE + entry.filename: err})
    with pytest.raises(SnapshotMismatchError) as info:
        ensure_file(entry, tmp_path, BASE, fetch)
    assert info.value.__cause__ is err
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("filename", ["", "../evil.csv", "a/b.csv", "a" + chr(92) + "b.csv"])
def test_unsafe_filename_is_rejected(tmp_path: Path, filename: str) -> None:
    with pytest.raises(ValueError, match="filename"):
        ensure_file(_entry(filename=filename), tmp_path, BASE, FakeFetcher({}))
