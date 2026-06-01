from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.commandlets import run_unreal_commandlet
from ue_maintainer_mcp.reports import release_preflight, review_report

FIXTURE = Path(__file__).parent / "fixtures" / "sample_project"


def test_release_preflight_returns_markdown() -> None:
    result = release_preflight(str(FIXTURE))

    assert "markdown" in result
    assert "project_snapshot" in result["outputs"]
    assert result["status"] in {"pass", "warn", "fail"}


def test_review_report_accepts_supplied_findings() -> None:
    result = review_report(
        supplied_findings=[
            {
                "severity": "blocking",
                "path": "Source/SampleGame/Foo.cpp",
                "message": "Fixture issue",
                "confidence": "high",
            }
        ]
    )

    assert result["status"] == "fail"
    assert "Fixture issue" in result["markdown"]


def test_review_report_compacts_changed_areas_and_adds_role_focus() -> None:
    result = review_report(project_path=str(FIXTURE), role="qa")

    assert result["role"] == "qa"
    assert "Role Focus" in result["markdown"]
    assert result["summary"]["warnings"] >= 0


def test_commandlet_is_dry_run_by_default() -> None:
    result = run_unreal_commandlet("list_tests", str(FIXTURE))

    assert result["status"] == "dry_run"
    assert "UnrealEditor-Cmd" in result["argv"][0]
