from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

ASSET_EXTENSIONS = {".uasset", ".umap"}
SOFT_REF_RE = re.compile(r"(/Game/[A-Za-z0-9_./-]+)")


def _asset_key(path: Path, content_root: Path) -> str:
    relative = path.relative_to(content_root).with_suffix("").as_posix()
    return f"/Game/{relative}"


def _iter_assets(root: Path) -> list[Path]:
    content = root / "Content"
    if not content.exists():
        return []
    return sorted(path for path in content.rglob("*") if path.suffix.lower() in ASSET_EXTENSIONS)


def _load_asset_registry_export(asset_registry_path: str | None) -> dict[str, Any] | None:
    if not asset_registry_path:
        return None
    path = Path(asset_registry_path).expanduser().resolve()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    entries = raw.get("assets", raw if isinstance(raw, list) else [])
    if not isinstance(entries, list):
        return None
    assets: dict[str, dict[str, Any]] = {}
    dependencies: dict[str, list[str]] = {}
    referencers: dict[str, list[str]] = defaultdict(list)
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = (
            entry.get("package_name")
            or entry.get("packageName")
            or entry.get("object_path")
            or entry.get("path")
        )
        if not isinstance(name, str):
            continue
        deps = entry.get("dependencies") or entry.get("depends_on") or []
        deps = [dep for dep in deps if isinstance(dep, str)]
        assets[name] = entry
        dependencies[name] = deps
        for dep in deps:
            referencers[dep].append(name)
    return {
        "path": path.as_posix(),
        "assets": assets,
        "dependencies": dependencies,
        "referencers": dict(referencers),
    }


def _audit_from_registry(registry: dict[str, Any]) -> dict[str, Any]:
    assets = registry["assets"]
    findings = []
    for asset, deps in registry["dependencies"].items():
        for dep in deps:
            if dep not in assets:
                findings.append(
                    {
                        "type": "missing_registry_dependency",
                        "asset": asset,
                        "dependency": dep,
                        "confidence": "high",
                    }
                )
    return {
        "registry_used": True,
        "registry_path": registry["path"],
        "registry_asset_count": len(assets),
        "registry_dependency_count": sum(
            len(deps) for deps in registry["dependencies"].values()
        ),
        "registry_findings": findings,
    }


def asset_dependency_audit(
    project_path: str | None = None,
    paths: list[str] | None = None,
    mode: str = "all",
    asset_registry_path: str | None = None,
) -> dict[str, Any]:
    root = Path(project_path or ".").expanduser().resolve()
    content_root = root / "Content"
    assets = _iter_assets(root)
    known_assets = (
        {_asset_key(path, content_root): path for path in assets} if content_root.exists() else {}
    )
    findings: list[dict[str, Any]] = []
    referencers: dict[str, list[str]] = defaultdict(list)

    candidate_files = [Path(p) for p in paths] if paths else assets
    for raw_path in candidate_files:
        path = raw_path if raw_path.is_absolute() else root / raw_path
        text_like = {".uasset", ".umap", ".ini", ".txt", ".json"}
        if not path.exists() or path.suffix.lower() not in text_like:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for ref in sorted(set(SOFT_REF_RE.findall(text))):
            referencers[ref].append(path.as_posix())
            if ref not in known_assets and mode in {"all", "missing"}:
                findings.append(
                    {
                        "type": "missing_soft_reference",
                        "reference": ref,
                        "referencer": path.as_posix(),
                        "confidence": "low",
                        "note": (
                            "Detected from text scan; binary assets need Asset Registry "
                            "export for higher fidelity."
                        ),
                    }
                )

    unused_candidates = []
    if mode in {"all", "unused"}:
        for key, path in known_assets.items():
            if key not in referencers:
                unused_candidates.append(
                    {
                        "asset": key,
                        "path": path.as_posix(),
                        "confidence": "low",
                        "note": (
                            "No text references found; binary references are not inspected "
                            "in phase 1."
                        ),
                    }
                )

    registry = _load_asset_registry_export(asset_registry_path)
    registry_result = _audit_from_registry(registry) if registry else {"registry_used": False}
    registry_findings = registry_result.get("registry_findings", [])

    all_findings = registry_findings + findings
    return {
        "status": "warn" if all_findings else "pass",
        "project_root": root.as_posix(),
        "assets_scanned": len(assets),
        "known_asset_count": len(known_assets),
        "findings": all_findings,
        "unused_candidates": unused_candidates[:100],
        "registry": registry_result,
        "limitations": [
            (
                "Filesystem text scanning is low fidelity. Provide asset_registry_path "
                "for graph-backed dependency findings."
            )
            if registry is None
            else "Registry-backed findings are available for dependencies in the export.",
        ],
    }
