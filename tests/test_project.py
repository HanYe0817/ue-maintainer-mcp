from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.project import project_snapshot

FIXTURE = Path(__file__).parent / "fixtures" / "sample_project"


def test_project_snapshot_detects_project_modules_plugins_and_redacts_config() -> None:
    snapshot = project_snapshot(str(FIXTURE))

    assert snapshot["project"]["name"] == "SampleGame"
    assert snapshot["project"]["engine_association"] == "5.7"
    assert any(module["name"] == "SampleGame" for module in snapshot["source_modules"])
    assert any(plugin["name"] == "SamplePlugin" for plugin in snapshot["project_plugins"])

    config_entries = snapshot["config"][0]["sections"]["OnlineSubsystem"]
    assert {"key": "ApiKey", "value": "<redacted>"} in config_entries
