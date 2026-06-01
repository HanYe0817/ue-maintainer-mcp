from __future__ import annotations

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


def asset_dependency_audit(
    project_path: str | None = None,
    paths: list[str] | None = None,
    mode: str = "all",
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

    return {
        "status": "warn" if findings else "pass",
        "project_root": root.as_posix(),
        "assets_scanned": len(assets),
        "known_asset_count": len(known_assets),
        "findings": findings,
        "unused_candidates": unused_candidates[:100],
        "limitations": [
            "Phase 1 uses filesystem and text scanning only.",
            (
                "Use exported Asset Registry data or the optional editor adapter for "
                "production-grade reference fidelity."
            ),
        ],
    }
