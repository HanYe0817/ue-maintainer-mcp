from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.diff import classify_unreal_path, diff_impact

FIXTURES = Path(__file__).parent / "fixtures"


def test_classify_unreal_paths() -> None:
    assert classify_unreal_path("Source/Game/Public/Foo.h") == "source"
    assert classify_unreal_path("Source/Game/Game.Build.cs") == "build_script"
    assert classify_unreal_path("Content/Maps/Test.umap") == "asset"
    assert classify_unreal_path("Config/DefaultEngine.ini") == "config"


def test_diff_impact_groups_changed_files_and_suggests_checks() -> None:
    diff_text = (FIXTURES / "sample.diff").read_text(encoding="utf-8")
    result = diff_impact(diff_text=diff_text, project_path=str(FIXTURES / "sample_project"))

    assert result["changed_file_count"] == 3
    assert "source" in result["groups"]
    assert "asset" in result["groups"]
    assert "config" in result["groups"]
    assert "run_tests" in result["suggested_checks"]
    assert "validate_assets" in result["suggested_checks"]
