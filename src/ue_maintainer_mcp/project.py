from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SECRET_KEY_RE = re.compile(r"(secret|token|password|apikey|api_key|accesskey|privatekey)", re.I)


def resolve_project_path(project_path: str | None = None) -> Path:
    """Resolve a project root from a root path or `.uproject` path."""
    path = Path(project_path or ".").expanduser().resolve()
    if path.is_file() and path.suffix == ".uproject":
        return path.parent
    return path


def find_uproject(project_path: str | None = None) -> Path | None:
    root = resolve_project_path(project_path)
    if root.is_file() and root.suffix == ".uproject":
        return root
    candidates = sorted(root.glob("*.uproject"))
    if candidates:
        return candidates[0]
    return None


def _read_json_file(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        return {"_error": f"Invalid JSON: {exc}"}
    except OSError as exc:
        return {"_error": f"Could not read file: {exc}"}


def _relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _summarize_json_descriptor(path: Path, root: Path) -> dict[str, Any]:
    data = _read_json_file(path)
    modules = data.get("Modules", []) if isinstance(data.get("Modules"), list) else []
    plugins = data.get("Plugins", []) if isinstance(data.get("Plugins"), list) else []
    return {
        "path": _relative(path, root),
        "name": path.stem,
        "engine_association": data.get("EngineAssociation"),
        "file_version": data.get("FileVersion"),
        "category": data.get("Category"),
        "description": data.get("Description"),
        "modules": [
            {
                "name": module.get("Name"),
                "type": module.get("Type"),
                "loading_phase": module.get("LoadingPhase"),
            }
            for module in modules
            if isinstance(module, dict)
        ],
        "plugins": [
            {
                "name": plugin.get("Name"),
                "enabled": plugin.get("Enabled"),
                "target_allow_list": plugin.get("TargetAllowList")
                or plugin.get("WhitelistTargets"),
            }
            for plugin in plugins
            if isinstance(plugin, dict)
        ],
        "error": data.get("_error"),
    }


def _parse_cs_identifier(path: Path) -> str:
    return path.name.removesuffix(".Build.cs").removesuffix(".Target.cs")


def discover_source_modules(root: Path) -> list[dict[str, Any]]:
    modules: list[dict[str, Any]] = []
    for build_file in sorted(root.glob("**/*.Build.cs")):
        if _is_ignored_path(build_file):
            continue
        modules.append(
            {
                "name": _parse_cs_identifier(build_file),
                "path": _relative(build_file, root),
                "kind": "module",
            }
        )
    for target_file in sorted(root.glob("**/*.Target.cs")):
        if _is_ignored_path(target_file):
            continue
        modules.append(
            {
                "name": _parse_cs_identifier(target_file),
                "path": _relative(target_file, root),
                "kind": "target",
            }
        )
    return modules


def discover_project_plugins(root: Path) -> list[dict[str, Any]]:
    plugins = []
    for plugin_file in sorted(root.glob("Plugins/**/*.uplugin")):
        if _is_ignored_path(plugin_file):
            continue
        summary = _summarize_json_descriptor(plugin_file, root)
        summary["source"] = "project"
        plugins.append(summary)
    return plugins


def _is_ignored_path(path: Path) -> bool:
    ignored = {"Binaries", "Intermediate", "Saved", "DerivedDataCache", ".git"}
    return any(part in ignored for part in path.parts)


def parse_unreal_ini(path: Path) -> dict[str, Any]:
    sections: dict[str, list[dict[str, str]]] = {}
    current = "GLOBAL"
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError as exc:
        return {"path": path.as_posix(), "error": str(exc), "sections": {}}

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1]
            sections.setdefault(current, [])
            continue
        if "=" in stripped:
            key, value = stripped.split("=", 1)
            clean_key = key.strip().lstrip("+-!")
            clean_value = "<redacted>" if SECRET_KEY_RE.search(clean_key) else value.strip()
            sections.setdefault(current, []).append({"key": key.strip(), "value": clean_value})
    return {"path": path.as_posix(), "sections": sections}


def discover_config(root: Path) -> list[dict[str, Any]]:
    config_files = []
    for path in sorted((root / "Config").glob("*.ini")):
        parsed = parse_unreal_ini(path)
        parsed["path"] = _relative(path, root)
        config_files.append(parsed)
    return config_files


def project_snapshot(
    project_path: str | None = None,
    include_plugins: bool = True,
    include_modules: bool = True,
    include_config: bool = True,
) -> dict[str, Any]:
    root = resolve_project_path(project_path)
    uproject = find_uproject(str(root))
    warnings: list[str] = []
    project: dict[str, Any] | None = None

    if uproject is None:
        warnings.append("No .uproject file found at project root.")
    else:
        project = _summarize_json_descriptor(uproject, root)
        if project.get("error"):
            warnings.append(f"Could not parse {project['path']}: {project['error']}")

    result: dict[str, Any] = {
        "project_root": root.as_posix(),
        "project": project,
        "detected_directories": {
            name: (root / name).exists()
            for name in ["Source", "Plugins", "Content", "Config", "Tests"]
        },
        "warnings": warnings,
    }
    if include_modules:
        result["source_modules"] = discover_source_modules(root)
    if include_plugins:
        result["project_plugins"] = discover_project_plugins(root)
    if include_config:
        result["config"] = discover_config(root)
    return result
