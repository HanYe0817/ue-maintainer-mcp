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
    files = []
    for line in status_text.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        if " -> " in path:
            old_path, new_path = path.split(" -> ", 1)
            files.extend([old_path.strip('"'), new_path.strip('"')])
        else:
            files.append(path.strip('"'))
    return sorted(set(files))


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
    raw_diff = diff_text if diff_text is not None else _run_git_diff(base_ref, head_ref, root)
    changed_files = set(_changed_files_from_diff(raw_diff))
    if diff_text is None and base_ref is None and head_ref is None:
        status_text = _run_git_status(root)
        changed_files.update(_changed_files_from_status(status_text))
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
        "suggested_checks": sorted(set(suggested_tests)),
        "findings": findings if detail_level != "summary" else findings[:10],
        "confidence": "medium" if changed_files else "low",
        "git_status_entry_count": len(status_text.splitlines()) if status_text else None,
    }
    return result
