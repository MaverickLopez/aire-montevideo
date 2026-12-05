"""Checksum-verified download of snapshot files, with release fallback."""

import shutil
import urllib.request
from collections.abc import Callable
from pathlib import Path

from aire.manifest import ManifestEntry, sha256_file

Fetcher = Callable[[str, Path], None]

TIMEOUT_SECONDS = 60


class SnapshotMismatchError(Exception):
    """Neither the catalog nor the release copy matches the manifest checksum."""


def http_fetch(url: str, dest: Path) -> None:
    """Stream ``url`` to ``dest``."""
    with (
        urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response,  # noqa: S310
        dest.open("wb") as out,
    ):
        shutil.copyfileobj(response, out)


def ensure_file(
    entry: ManifestEntry,
    raw_dir: Path,
    fallback_base_url: str,
    fetch: Fetcher = http_fetch,
) -> Path:
    """Return the verified local copy of ``entry``, downloading it if needed.

    Tries the cache, then the catalog URL, then the release fallback. A file is
    only ever left in ``raw_dir`` under its final name if its SHA-256 matches.
    """
    if not entry.filename or "/" in entry.filename or "\\" in entry.filename:
        msg = f"Unsafe manifest filename: {entry.filename!r}"
        raise ValueError(msg)
    raw_dir.mkdir(parents=True, exist_ok=True)
    final = raw_dir / entry.filename
    part = raw_dir / (entry.filename + ".part")

    if final.exists():
        if sha256_file(final) == entry.sha256:
            return final
        final.unlink()

    catalog_sha = "unavailable (network error)"
    try:
        fetch(entry.url, part)
    except OSError:
        part.unlink(missing_ok=True)
    else:
        catalog_sha = sha256_file(part)
        if catalog_sha == entry.sha256:
            part.replace(final)
            return final

    try:
        fetch(fallback_base_url + entry.filename, part)
        fallback_sha = sha256_file(part)
    except OSError as err:
        part.unlink(missing_ok=True)
        msg = (
            f"{entry.filename}: catalog copy sha256 {catalog_sha}; release fallback "
            f"could not be fetched ({err}); expected {entry.sha256}."
        )
        raise SnapshotMismatchError(msg) from err
    if fallback_sha == entry.sha256:
        part.replace(final)
        return final

    part.unlink(missing_ok=True)
    msg = (
        f"{entry.filename}: catalog copy sha256 {catalog_sha}, release fallback "
        f"sha256 {fallback_sha}, expected {entry.sha256}. Run "
        '"python -m aire snapshot" to take a new snapshot (published figures will change).'
    )
    raise SnapshotMismatchError(msg)
