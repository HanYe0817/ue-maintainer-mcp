from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.diff import (
    _changed_files_from_status,
    changed_area_summary,
    classify_unreal_path,
    diff_impact,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_classify_unreal_paths() -> None:
    assert classify_unreal_path("Source/Game/Public/Foo.h") == "source"
    assert classify_unreal_path("Source/Game/Game.Build.cs") == "build_script"
    assert classify_unreal_path("Content/Maps/Test.umap") == "asset"
    assert classify_unreal_path("Config/DefaultEngine.ini") == "config"


def test_diff_impact_groups_changed_files_and_suggests_checks() -> None:
    diff_text = (FIXTURES / "sample.diff").read_text(encoding="utf-8")
    result = diff_impact(diff_text=diff_text, project_path=str(FIXTURES / "sample_project"))

    assert result["changed_file_count"] == 4
    assert "source" in result["groups"]
    assert "asset" in result["groups"]
    assert "config" in result["groups"]
    assert "run_tests" in result["suggested_checks"]
    assert "validate_assets" in result["suggested_checks"]


def test_changed_files_from_status_includes_untracked_and_renames() -> None:
    status = "\n".join(
        [
            " M Source/Game/Foo.cpp",
            "A  Content/NewAsset.uasset",
            "?? Source/Game/NewTest.cpp",
            "R  Source/Game/Old.cpp -> Source/Game/New.cpp",
        ]
    )

    files = _changed_files_from_status(status)

    assert "Content/NewAsset.uasset" in files
    assert "Source/Game/NewTest.cpp" in files
    assert "Source/Game/Old.cpp" in files
    assert "Source/Game/New.cpp" in files


def test_changed_area_summary_groups_files() -> None:
    diff_text = (FIXTURES / "sample.diff").read_text(encoding="utf-8")
    result = diff_impact(diff_text=diff_text, project_path=str(FIXTURES / "sample_project"))

    assert any(area["area"] == "Content/Maps" for area in result["changed_areas"])


def test_changed_area_summary_tool_shape() -> None:
    result = changed_area_summary(project_path=str(FIXTURES / "sample_project"))

    assert "changed_areas" in result
