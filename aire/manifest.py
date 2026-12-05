"""Snapshot manifest: which files were downloaded, and their checksums."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class ManifestEntry:
    id: str
    name: str
    url: str
    filename: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class Manifest:
    package_id: str
    cutoff: date
    fallback_base_url: str
    resources: tuple[ManifestEntry, ...]


def sha256_file(path: Path) -> str:
    """Hex SHA-256 of a file, read in 1 MiB blocks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def save_manifest(m: Manifest, path: Path) -> None:
    data = {
        "package_id": m.package_id,
        "cutoff": m.cutoff.isoformat(),
        "fallback_base_url": m.fallback_base_url,
        "resources": [asdict(e) for e in m.resources],
    }
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def load_manifest(path: Path) -> Manifest:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Manifest(
        package_id=data["package_id"],
        cutoff=date.fromisoformat(data["cutoff"]),
        fallback_base_url=data["fallback_base_url"],
        resources=tuple(ManifestEntry(**e) for e in data["resources"]),
    )
