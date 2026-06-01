from __future__ import annotations

from typing import Any

from .assets import asset_dependency_audit
from .diff import diff_impact
from .project import project_snapshot


def _status_from_findings(findings: list[dict[str, Any]]) -> str:
    if any(item.get("severity") == "blocking" for item in findings):
        return "fail"
    if findings:
        return "warn"
    return "pass"


def review_report(
    source: str = "current_git_diff",
    supplied_findings: list[dict[str, Any]] | None = None,
    format: str = "both",
    tone: str = "balanced",
    project_path: str | None = None,
    role: str = "maintainer",
    compact: bool = True,
) -> dict[str, Any]:
    if supplied_findings is not None:
        findings = supplied_findings
        impact = None
    else:
        impact = diff_impact(project_path=project_path)
        findings = _findings_from_impact(impact, compact)

    blocking = [item for item in findings if item.get("severity") == "blocking"]
    warnings = [item for item in findings if item.get("severity", "warning") == "warning"]
    suggestions = [item for item in findings if item.get("severity") == "suggestion"]

    markdown = _render_review_markdown(blocking, warnings, suggestions, impact, tone, role)
    result: dict[str, Any] = {
        "status": _status_from_findings(findings),
        "source": source,
        "role": role,
        "blocking": blocking,
        "warnings": warnings,
        "suggestions": suggestions,
        "summary": {
            "blocking": len(blocking),
            "warnings": len(warnings),
            "suggestions": len(suggestions),
        },
    }
    if format in {"markdown", "both"}:
        result["markdown"] = markdown
    return result


def _findings_from_impact(impact: dict[str, Any], compact: bool) -> list[dict[str, Any]]:
    if compact and impact.get("changed_areas"):
        findings = []
        for area in impact["changed_areas"]:
            focus = ", ".join(area.get("suggested_focus", [])) or "general review"
            categories = ", ".join(
                f"{name}={count}" for name, count in area.get("categories", {}).items()
            )
            statuses = ", ".join(
                f"{name}={count}" for name, count in area.get("statuses", {}).items()
            )
            findings.append(
                {
                    "severity": "warning",
                    "path": area["area"],
                    "message": (
                        f"{area['file_count']} changed files ({categories}; {statuses}). "
                        f"Suggested focus: {focus}."
                    ),
                    "confidence": "medium",
                }
            )
        return findings
    return [
        {
            "severity": "warning",
            "path": finding["path"],
            "message": "; ".join(finding.get("risk_hints", [])),
            "confidence": finding.get("confidence", "medium"),
        }
        for finding in impact.get("findings", [])
    ]


def _render_review_markdown(
    blocking: list[dict[str, Any]],
    warnings: list[dict[str, Any]],
    suggestions: list[dict[str, Any]],
    impact: dict[str, Any] | None,
    tone: str,
    role: str,
) -> str:
    lines = ["# Unreal Maintainer Review", ""]
    lines.append(f"Tone: {tone}")
    lines.append(f"Role: {role}")
    if impact:
        lines.append(f"Changed files: {impact.get('changed_file_count', 0)}")
        checks = ", ".join(impact.get("suggested_checks", [])) or "None"
        lines.append(f"Suggested checks: {checks}")
        role_focus = _role_focus(role, impact)
        if role_focus:
            lines.append("")
            lines.append("## Role Focus")
            lines.extend(f"- {item}" for item in role_focus)
    lines.append("")
    for title, items in [
        ("Blocking Issues", blocking),
        ("Warnings", warnings),
        ("Suggestions", suggestions),
    ]:
        lines.append(f"## {title}")
        if not items:
            lines.append("- None")
        for item in items:
            path = item.get("path", "unknown")
            confidence = item.get("confidence", "unknown")
            lines.append(f"- `{path}`: {item.get('message', 'No message')} ({confidence})")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def _role_focus(role: str, impact: dict[str, Any]) -> list[str]:
    role = role.lower()
    checks = impact.get("suggested_checks", [])
    areas = impact.get("changed_areas", [])
    asset_count = sum(area.get("categories", {}).get("asset", 0) for area in areas)
    source_count = sum(area.get("categories", {}).get("source", 0) for area in areas)
    config_count = sum(area.get("categories", {}).get("config", 0) for area in areas)
    if role in {"qa", "tester"}:
        return [
            f"Retest changed gameplay/content areas across {len(areas)} changed area groups.",
            f"Prioritize checks: {', '.join(checks) or 'None'}.",
        ]
    if role in {"tech_artist", "artist", "content"}:
        return [
            f"Review {asset_count} changed asset/map files for references, naming, and validation.",
            "Run Data Validation and map checks before approval.",
        ]
    if role in {"build_engineer", "build", "ci"}:
        return [
            f"Run build/cook/test plan: {', '.join(checks) or 'None'}.",
            "Compare failures against baseline before reporting blockers.",
        ]
    if role in {"producer", "production"}:
        return [
            f"Track release risk across {len(areas)} changed areas.",
            "Escalate only new blockers from validation, cook, tests, or platform checks.",
        ]
    return [
        (
            f"Review {source_count} source changes, {asset_count} asset changes, "
            f"and {config_count} config changes."
        ),
        f"Suggested validation: {', '.join(checks) or 'None'}.",
    ]


def release_preflight(
    project_path: str,
    profile: str = "plugin",
    checks: list[str] | None = None,
) -> dict[str, Any]:
    checks = checks or ["project_snapshot", "asset_dependency_audit"]
    outputs: dict[str, Any] = {}

    if "project_snapshot" in checks:
        outputs["project_snapshot"] = project_snapshot(project_path=project_path)
    if "asset_dependency_audit" in checks:
        outputs["asset_dependency_audit"] = asset_dependency_audit(project_path=project_path)

    findings = []
    snapshot = outputs.get("project_snapshot", {})
    for warning in snapshot.get("warnings", []):
        findings.append({"severity": "warning", "message": warning})
    asset_audit = outputs.get("asset_dependency_audit", {})
    for finding in asset_audit.get("findings", []):
        findings.append(
            {"severity": "warning", "message": finding.get("type"), "evidence": finding}
        )

    markdown = _render_preflight_markdown(profile, outputs, findings)
    return {
        "status": _status_from_findings(findings),
        "profile": profile,
        "checks": checks,
        "outputs": outputs,
        "findings": findings,
        "markdown": markdown,
    }


def _render_preflight_markdown(
    profile: str,
    outputs: dict[str, Any],
    findings: list[dict[str, Any]],
) -> str:
    lines = ["# Unreal Release Preflight", "", f"Profile: {profile}", ""]
    lines.append("## Checks")
    for name in outputs:
        lines.append(f"- {name}: complete")
    lines.append("")
    lines.append("## Findings")
    if not findings:
        lines.append("- None")
    for finding in findings:
        severity = finding.get("severity", "warning")
        message = finding.get("message", "No message")
        lines.append(f"- {severity}: {message}")
    return "\n".join(lines).strip() + "\n"
