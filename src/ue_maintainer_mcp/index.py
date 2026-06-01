from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from .diff import changed_area_summary
from .project import project_snapshot


def _content_inventory(root: Path, max_examples: int = 5) -> list[dict[str, Any]]:
    content = root / "Content"
    if not content.exists():
        return []
    buckets: dict[str, dict[str, Any]] = {}
    for path in content.rglob("*"):
        if not path.is_file():
            continue
        try:
            relative = path.relative_to(content).parts
        except ValueError:
            continue
        area = relative[0] if relative else "Content"
        bucket = buckets.setdefault(
            area,
            {
                "area": f"Content/{area}",
                "file_count": 0,
                "extensions": defaultdict(int),
                "examples": [],
            },
        )
        bucket["file_count"] += 1
        bucket["extensions"][path.suffix.lower() or "<none>"] += 1
        if len(bucket["examples"]) < max_examples:
            bucket["examples"].append(path.relative_to(root).as_posix())
    compact = []
    for bucket in buckets.values():
        bucket["extensions"] = dict(
            sorted(bucket["extensions"].items(), key=lambda item: item[1], reverse=True)
        )
        compact.append(bucket)
    return sorted(compact, key=lambda item: item["file_count"], reverse=True)


def _module_inventory(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    by_name: dict[str, dict[str, Any]] = {}
    for module in snapshot.get("source_modules", []):
        name = module.get("name")
        if not name:
            continue
        entry = by_name.setdefault(name, {"name": name, "kinds": [], "paths": []})
        entry["kinds"].append(module.get("kind"))
        entry["paths"].append(module.get("path"))
    return sorted(by_name.values(), key=lambda item: item["name"])


def project_index(
    project_path: str | None = None,
    include_content: bool = True,
    include_changed_areas: bool = True,
    max_content_areas: int = 50,
) -> dict[str, Any]:
    root = Path(project_path or ".").expanduser().resolve()
    snapshot = project_snapshot(str(root), include_config=False)
    project = snapshot.get("project") or {}
    plugins = [
        {
            "name": plugin.get("name"),
            "module_count": len(plugin.get("modules", [])),
            "path": plugin.get("path"),
            "category": plugin.get("category"),
        }
        for plugin in snapshot.get("project_plugins", [])
    ]
    result: dict[str, Any] = {
        "project_root": root.as_posix(),
        "project": {
            "name": project.get("name"),
            "engine_association": project.get("engine_association"),
            "module_count": len(project.get("modules", [])),
            "enabled_plugin_count": len(project.get("plugins", [])),
        },
        "detected_directories": snapshot.get("detected_directories", {}),
        "modules": _module_inventory(snapshot),
        "plugins": plugins,
        "warnings": snapshot.get("warnings", []),
    }
    if include_content:
        result["content_areas"] = _content_inventory(root)[:max_content_areas]
    if include_changed_areas:
        result["changed_area_summary"] = changed_area_summary(str(root), max_areas=25)
    return result
