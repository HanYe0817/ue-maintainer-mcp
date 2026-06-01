from __future__ import annotations

import re
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

DIFF_FILE_RE = re.compile(r"^\+\+\+ b/(.+)$", re.MULTILINE)
DIFF_GIT_RE = re.compile(r"^diff --git a/(.+?) b/(.+)$", re.MULTILINE)


def _run_git_diff(base_ref: str | None, head_ref: str | None, cwd: Path) -> str:
    if base_ref and head_ref:
        args = ["git", "diff", "--no-ext-diff", f"{base_ref}...{head_ref}"]
    elif base_ref:
        args = ["git", "diff", "--no-ext-diff", base_ref]
    else:
        args = ["git", "diff", "--no-ext-diff"]
    completed = subprocess.run(
        args,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return completed.stdout


def _run_git_status(cwd: Path) -> str:
    completed = subprocess.run(
        ["git", "status", "--porcelain=v1"],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return completed.stdout


def _changed_files_from_diff(diff_text: str) -> list[str]:
    files = []
    for match in DIFF_GIT_RE.finditer(diff_text):
        old_path, new_path = match.groups()
        files.extend([old_path.strip(), new_path.strip()])
    for match in DIFF_FILE_RE.finditer(diff_text):
        path = match.group(1).strip()
        if path != "/dev/null":
            files.append(path)
    return sorted(path for path in set(files) if path != "/dev/null")


def _changed_files_from_status(status_text: str) -> list[str]:
    files = set()
    for entry in _status_entries(status_text):
        files.add(entry["path"])
        if entry.get("previous_path"):
            files.add(entry["previous_path"])
    return sorted(files)


def _status_entries(status_text: str) -> list[dict[str, str]]:
    entries = []
    for line in status_text.splitlines():
        if len(line) < 4:
            continue
        status = line[:2]
        path = line[3:].strip()
        if " -> " in path:
            old_path, new_path = path.split(" -> ", 1)
            entries.append(
                {
                    "status": status,
                    "path": new_path.strip('"'),
                    "previous_path": old_path.strip('"'),
                }
            )
        else:
            entries.append({"status": status, "path": path.strip('"')})
    return entries


def classify_unreal_path(path: str) -> str:
    lower = path.lower()
    if lower.endswith((".build.cs", ".target.cs")):
        return "build_script"
    if lower.endswith((".cpp", ".h", ".hpp", ".inl", ".cs")):
        return "source"
    if lower.endswith((".uproject", ".uplugin")):
        return "descriptor"
    if "/config/" in f"/{lower}" or lower.endswith(".ini"):
        return "config"
    if lower.endswith((".uasset", ".umap")) or "/content/" in f"/{lower}":
        return "asset"
    if lower.startswith(".github/") or "/workflows/" in lower:
        return "ci"
    if lower.endswith((".md", ".rst", ".txt")):
        return "docs"
    return "other"


def _module_guess(path: str) -> str | None:
    parts = Path(path).parts
    lowered = [part.lower() for part in parts]
    if "source" in lowered:
        index = lowered.index("source")
        if len(parts) > index + 1:
            return parts[index + 1]
    if "plugins" in lowered:
        index = lowered.index("plugins")
        if len(parts) > index + 1:
            return parts[index + 1]
    return None


def _changed_area(path: str) -> str:
    parts = Path(path).parts
    if not parts:
        return "root"
    lowered = [part.lower() for part in parts]
    if lowered[0] == "content":
        return "/".join(parts[:2]) if len(parts) > 1 else "Content"
    if lowered[0] == "source":
        return "/".join(parts[:2]) if len(parts) > 1 else "Source"
    if lowered[0] == "plugins":
        return "/".join(parts[:3]) if len(parts) > 2 else "/".join(parts)
    if lowered[0] == "config":
        return "Config"
    if lowered[0] == ".github":
        return ".github"
    return parts[0]


def _status_label(status: str | None) -> str:
    if not status:
        return "modified"
    if "?" in status:
        return "untracked"
    if "A" in status:
        return "added"
    if "D" in status:
        return "deleted"
    if "R" in status:
        return "renamed"
    if "M" in status:
        return "modified"
    return "changed"


def summarize_changed_areas(
    changed_files: list[str],
    status_entries: list[dict[str, str]] | None = None,
    max_areas: int = 25,
) -> list[dict[str, Any]]:
    status_by_path = {entry["path"]: entry.get("status") for entry in status_entries or []}
    buckets: dict[str, dict[str, Any]] = {}
    for path in changed_files:
        area = _changed_area(path)
        category = classify_unreal_path(path)
        status_label = _status_label(status_by_path.get(path))
        bucket = buckets.setdefault(
            area,
            {
                "area": area,
                "file_count": 0,
                "categories": defaultdict(int),
                "statuses": defaultdict(int),
                "examples": [],
                "suggested_focus": [],
            },
        )
        bucket["file_count"] += 1
        bucket["categories"][category] += 1
        bucket["statuses"][status_label] += 1
        if len(bucket["examples"]) < 5:
            bucket["examples"].append(path)

    summaries = []
    for bucket in buckets.values():
        categories = dict(sorted(bucket["categories"].items()))
        statuses = dict(sorted(bucket["statuses"].items()))
        focus = []
        if categories.get("asset"):
            focus.append("asset validation")
        if categories.get("source") or categories.get("build_script"):
            focus.append("build and automation tests")
        if categories.get("config") or categories.get("descriptor"):
            focus.append("configuration and packaging review")
        bucket["categories"] = categories
        bucket["statuses"] = statuses
        bucket["suggested_focus"] = focus
        summaries.append(bucket)
    return sorted(summaries, key=lambda item: item["file_count"], reverse=True)[:max_areas]


def _risk_hints(path: str, category: str) -> list[str]:
    hints = []
    lower = path.lower()
    if category == "build_script":
        hints.append("Build graph or module dependency may have changed.")
    if category == "descriptor":
        hints.append("Project/plugin descriptor changed; validate module and plugin loading.")
    if category == "config":
        hints.append("Configuration changed; check runtime/editor settings and secrets redaction.")
    if category == "asset":
        hints.append("Asset or map changed; run asset dependency audit and map/data validation.")
    if lower.endswith(".h"):
        hints.append("Public C++ header changed; downstream modules may need rebuilds.")
    if "public" in lower and category == "source":
        hints.append("Public source path changed; API consumers may be affected.")
    return hints


def diff_impact(
    base_ref: str | None = None,
    head_ref: str | None = None,
    diff_text: str | None = None,
    detail_level: str = "standard",
    project_path: str | None = None,
) -> dict[str, Any]:
    root = Path(project_path or ".").expanduser().resolve()
    status_text = ""
    raw_diff = ""
    if diff_text is not None:
        raw_diff = diff_text
    elif base_ref is not None or head_ref is not None:
        raw_diff = _run_git_diff(base_ref, head_ref, root)
    changed_files = set(_changed_files_from_diff(raw_diff))
    status_entries: list[dict[str, str]] = []
    if diff_text is None and base_ref is None and head_ref is None:
        status_text = _run_git_status(root)
        status_entries = _status_entries(status_text)
        changed_files.update(entry["path"] for entry in status_entries)
    changed_files = sorted(changed_files)

    grouped: dict[str, list[str]] = defaultdict(list)
    modules: set[str] = set()
    findings: list[dict[str, Any]] = []

    for path in changed_files:
        category = classify_unreal_path(path)
        grouped[category].append(path)
        module = _module_guess(path)
        if module:
            modules.add(module)
        hints = _risk_hints(path, category)
        if hints:
            findings.append(
                {
                    "path": path,
                    "category": category,
                    "module": module,
                    "risk_hints": hints,
                    "confidence": "medium",
                }
            )

    suggested_tests = []
    if grouped.get("source") or grouped.get("build_script"):
        suggested_tests.extend(["build", "list_tests", "run_tests"])
    if grouped.get("asset"):
        suggested_tests.extend(["validate_assets", "map_check"])
    if grouped.get("descriptor") or grouped.get("config"):
        suggested_tests.extend(["release_preflight"])

    result: dict[str, Any] = {
        "changed_file_count": len(changed_files),
        "changed_files": changed_files if detail_level != "summary" else changed_files[:20],
        "groups": dict(sorted(grouped.items())),
        "affected_modules_or_plugins": sorted(modules),
        "changed_areas": summarize_changed_areas(changed_files, status_entries),
        "suggested_checks": sorted(set(suggested_tests)),
        "findings": findings if detail_level != "summary" else findings[:10],
        "confidence": "medium" if changed_files else "low",
        "git_status_entry_count": len(status_text.splitlines()) if status_text else None,
    }
    return result


def changed_area_summary(
    project_path: str | None = None,
    base_ref: str | None = None,
    head_ref: str | None = None,
    max_areas: int = 25,
) -> dict[str, Any]:
    impact = diff_impact(
        project_path=project_path,
        base_ref=base_ref,
        head_ref=head_ref,
        detail_level="summary",
    )
    return {
        "changed_file_count": impact["changed_file_count"],
        "git_status_entry_count": impact.get("git_status_entry_count"),
        "affected_modules_or_plugins": impact["affected_modules_or_plugins"],
        "suggested_checks": impact["suggested_checks"],
        "changed_areas": impact["changed_areas"][:max_areas],
    }
