from __future__ import annotations

from pathlib import Path

from ue_maintainer_mcp.logs import triage_unreal_logs


def test_triage_unreal_logs_finds_errors_and_crashes() -> None:
    logs = Path(__file__).parent / "fixtures" / "logs"
    result = triage_unreal_logs(str(logs))

    assert result["status"] == "fail"
    assert result["counts"]["error"] >= 1
    assert result["counts"]["crash"] >= 1
    assert result["deduped_issue_count"] >= 1
    assert any(finding["category"] == "blueprint" for finding in result["findings"])
    assert not any("chrome_main_delegate" in finding["message"] for finding in result["findings"])
