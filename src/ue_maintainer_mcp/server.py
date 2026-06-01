from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .api_index import api_lookup as api_lookup_core
from .assets import asset_dependency_audit as asset_dependency_audit_core
from .commandlets import run_unreal_commandlet as run_unreal_commandlet_core
from .diff import changed_area_summary as changed_area_summary_core
from .diff import diff_impact as diff_impact_core
from .index import project_index as project_index_core
from .logs import triage_unreal_logs as triage_unreal_logs_core
from .project import project_snapshot as project_snapshot_core
from .reports import release_preflight as release_preflight_core
from .reports import review_report as review_report_core

mcp = FastMCP("ue-maintainer-mcp", json_response=True)


@mcp.tool()
def project_index(
    project_path: str | None = None,
    include_content: bool = True,
    include_changed_areas: bool = True,
    max_content_areas: int = 50,
) -> dict[str, Any]:
    """Build a compact reusable Unreal project index."""
    return project_index_core(
        project_path,
        include_content,
        include_changed_areas,
        max_content_areas,
    )


@mcp.tool()
def project_snapshot(
    project_path: str | None = None,
    include_plugins: bool = True,
    include_modules: bool = True,
    include_config: bool = True,
) -> dict[str, Any]:
    """Summarize a UE project for review and maintenance."""
    return project_snapshot_core(project_path, include_plugins, include_modules, include_config)


@mcp.tool()
def changed_area_summary(
    project_path: str | None = None,
    base_ref: str | None = None,
    head_ref: str | None = None,
    max_areas: int = 25,
) -> dict[str, Any]:
    """Summarize changed areas without flooding the model context."""
    return changed_area_summary_core(project_path, base_ref, head_ref, max_areas)


@mcp.tool()
def diff_impact(
    base_ref: str | None = None,
    head_ref: str | None = None,
    diff_text: str | None = None,
    detail_level: str = "standard",
    project_path: str | None = None,
) -> dict[str, Any]:
    """Analyze a Git diff and estimate Unreal-specific impact."""
    return diff_impact_core(base_ref, head_ref, diff_text, detail_level, project_path)


@mcp.tool()
def asset_dependency_audit(
    project_path: str | None = None,
    paths: list[str] | None = None,
    mode: str = "all",
    asset_registry_path: str | None = None,
) -> dict[str, Any]:
    """Find asset dependency risks using safe read-only scans."""
    return asset_dependency_audit_core(project_path, paths, mode, asset_registry_path)


@mcp.tool()
def api_lookup(
    query: str,
    unreal_version: str | None = None,
    lookup_type: str = "search",
    index_path: str | None = None,
) -> dict[str, Any]:
    """Look up Unreal API symbols from a local version-aware index."""
    return api_lookup_core(query, unreal_version, lookup_type, index_path)


@mcp.tool()
def run_unreal_commandlet(
    command: str,
    project_path: str,
    args: dict[str, Any] | None = None,
    dry_run: bool = True,
    timeout_seconds: int = 1800,
) -> dict[str, Any]:
    """Build a safe allowlisted Unreal commandlet invocation."""
    return run_unreal_commandlet_core(command, project_path, args, dry_run, timeout_seconds)


@mcp.tool()
def triage_unreal_logs(
    log_path: str,
    category: str = "all",
    max_findings: int = 50,
    filter_noise: bool = True,
    dedupe: bool = True,
) -> dict[str, Any]:
    """Parse Unreal logs into actionable findings."""
    return triage_unreal_logs_core(log_path, category, max_findings, filter_noise, dedupe)


@mcp.tool()
def release_preflight(
    project_path: str,
    profile: str = "plugin",
    checks: list[str] | None = None,
) -> dict[str, Any]:
    """Generate a maintainer-facing release preflight report."""
    return release_preflight_core(project_path, profile, checks)


@mcp.tool()
def review_report(
    source: str = "current_git_diff",
    supplied_findings: list[dict[str, Any]] | None = None,
    format: str = "both",
    tone: str = "balanced",
    project_path: str | None = None,
    role: str = "maintainer",
    compact: bool = True,
) -> dict[str, Any]:
    """Generate a PR-review-ready report from findings or the current diff."""
    return review_report_core(source, supplied_findings, format, tone, project_path, role, compact)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
