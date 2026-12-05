import json
from pathlib import Path
from typing import Any

import pytest

from aire.ckan import parse_csv_resources


@pytest.fixture
def package_show() -> dict[str, Any]:
    path = Path(__file__).parent / "fixtures" / "package_show.json"
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def test_parse_keeps_only_downloadable_csv(package_show: dict[str, Any]) -> None:
    res = parse_csv_resources(package_show)
    assert [r.name for r in res] == ["PM 2.5 01-2024 - 04-2024", "PM 2.5 05-2024 - 08-2024"]
    assert res[0].filename == "pm_2_5_01_2024_04_2024.csv"
