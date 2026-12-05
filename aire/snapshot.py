"""Take a fresh snapshot of the catalog CSVs and record it in a manifest."""

from datetime import date
from pathlib import Path
from typing import Any

from aire import ckan
from aire.download import Fetcher, http_fetch
from aire.manifest import Manifest, ManifestEntry, save_manifest, sha256_file

RELEASE_URL_TEMPLATE = (
    "https://github.com/MaverickLopez/aire-montevideo/releases/download/snapshot-{cutoff}/"
)


def take_snapshot(
    raw_dir: Path,
    manifest_path: Path,
    cutoff: date,
    package: dict[str, Any],
    fetch: Fetcher = http_fetch,
) -> Manifest:
    """Download every CSV resource afresh and write the manifest.

    Existing cached copies are overwritten. Each file is fetched to ``.part``
    and renamed, so an interrupted run never leaves a partial file under its
    final name.
    """
    resources = ckan.parse_csv_resources(package)
    seen: set[str] = set()
    for resource in resources:
        name = resource.filename
        if not name or "/" in name or "\\" in name:
            msg = f"Unsafe resource filename: {name!r}"
            raise ValueError(msg)
        if name in seen:
            msg = f"Duplicate resource filename: {name!r}"
            raise ValueError(msg)
        seen.add(name)

    raw_dir.mkdir(parents=True, exist_ok=True)
    entries: list[ManifestEntry] = []
    for resource in resources:
        final = raw_dir / resource.filename
        part = raw_dir / (resource.filename + ".part")
        fetch(resource.url, part)
        part.replace(final)
        entries.append(
            ManifestEntry(
                id=resource.id,
                name=resource.name,
                url=resource.url,
                filename=resource.filename,
                sha256=sha256_file(final),
                size_bytes=final.stat().st_size,
            )
        )

    manifest = Manifest(
        package_id=ckan.PACKAGE_ID,
        cutoff=cutoff,
        fallback_base_url=RELEASE_URL_TEMPLATE.format(cutoff=cutoff.isoformat()),
        resources=tuple(entries),
    )
    save_manifest(manifest, manifest_path)
    return manifest
