from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.assets import asset_dependency_audit

FIXTURES = Path(__file__).parent / "fixtures"


def test_asset_dependency_audit_uses_registry_export() -> None:
    result = asset_dependency_audit(
        project_path=str(FIXTURES / "sample_project"),
        asset_registry_path=str(FIXTURES / "asset_registry.json"),
    )

    assert result["status"] == "warn"
    assert result["registry"]["registry_used"] is True
    assert result["registry"]["registry_asset_count"] == 2
    assert any(
        finding["type"] == "missing_registry_dependency" for finding in result["findings"]
    )
