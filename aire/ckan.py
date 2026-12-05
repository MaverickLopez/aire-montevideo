"""Read the CKAN catalog entry of the PM2.5 dataset."""

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

PACKAGE_ID = "intendencia-montevideo-datos-por-estacion-pm-2-5"
API_URL = "https://catalogodatos.gub.uy/api/3/action/package_show"
TIMEOUT_SECONDS = 60


@dataclass(frozen=True)
class CatalogResource:
    """A downloadable CSV resource listed in the catalog."""

    id: str
    name: str
    url: str
    filename: str


def parse_csv_resources(package_show: dict[str, Any]) -> list[CatalogResource]:
    """Return CSV resources with a non-empty URL, in catalog order."""
    resources: list[CatalogResource] = []
    for raw in package_show["result"]["resources"]:
        url = raw.get("url") or ""
        if raw.get("format") != "CSV" or not url:
            continue
        filename = urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]
        resources.append(
            CatalogResource(id=raw["id"], name=raw["name"], url=url, filename=filename)
        )
    return resources


def fetch_package(package_id: str = PACKAGE_ID) -> dict[str, Any]:
    """Call CKAN `package_show`; raise RuntimeError if the API reports failure."""
    query = urllib.parse.urlencode({"id": package_id})
    with urllib.request.urlopen(f"{API_URL}?{query}", timeout=TIMEOUT_SECONDS) as response:
        payload: dict[str, Any] = json.load(response)
    if not payload.get("success"):
        raise RuntimeError(f"CKAN package_show failed for {package_id!r}")
    return payload
