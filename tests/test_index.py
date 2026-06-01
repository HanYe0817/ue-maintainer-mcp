from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.index import project_index

FIXTURE = Path(__file__).parent / "fixtures" / "sample_project"


def test_project_index_returns_compact_inventory() -> None:
    result = project_index(str(FIXTURE), include_changed_areas=False)

    assert result["project"]["name"] == "SampleGame"
    assert any(module["name"] == "SampleGame" for module in result["modules"])
    assert any(plugin["name"] == "SamplePlugin" for plugin in result["plugins"])
