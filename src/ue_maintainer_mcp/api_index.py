from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_ENTRIES: list[dict[str, Any]] = [
    {
        "name": "AActor",
        "kind": "class",
        "module": "Engine",
        "include": "GameFramework/Actor.h",
        "notes": "Base class for actors that can be placed or spawned in a level.",
    },
    {
        "name": "UActorComponent",
        "kind": "class",
        "module": "Engine",
        "include": "Components/ActorComponent.h",
        "notes": "Base class for reusable behavior attached to actors.",
    },
    {
        "name": "UObject",
        "kind": "class",
        "module": "CoreUObject",
        "include": "UObject/Object.h",
        "notes": "Base class for most reflected Unreal Engine object types.",
    },
    {
        "name": "UE_LOG",
        "kind": "macro",
        "module": "Core",
        "include": "Logging/LogMacros.h",
        "signature": "UE_LOG(CategoryName, Verbosity, Format, ...)",
    },
]


def _load_index(index_path: str | None) -> list[dict[str, Any]]:
    if not index_path:
        return DEFAULT_ENTRIES
    path = Path(index_path).expanduser().resolve()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return DEFAULT_ENTRIES
    if isinstance(data, list):
        return [entry for entry in data if isinstance(entry, dict)]
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        return [entry for entry in data["entries"] if isinstance(entry, dict)]
    return DEFAULT_ENTRIES


def api_lookup(
    query: str,
    unreal_version: str | None = None,
    lookup_type: str = "search",
    index_path: str | None = None,
) -> dict[str, Any]:
    entries = _load_index(index_path)
    query_lower = query.lower()
    matches = []
    for entry in entries:
        haystack = " ".join(str(value) for value in entry.values()).lower()
        name = str(entry.get("name", "")).lower()
        if query_lower in name or query_lower in haystack:
            if lookup_type != "search" and entry.get("kind") != lookup_type:
                if lookup_type not in {"include", "signature", "deprecation", "module"}:
                    continue
            matches.append(entry)

    return {
        "query": query,
        "unreal_version": unreal_version,
        "lookup_type": lookup_type,
        "matches": matches[:25],
        "match_count": len(matches),
        "confidence": "low" if index_path is None else "medium",
        "note": _lookup_note(index_path),
    }


def _lookup_note(index_path: str | None) -> str:
    if index_path is None:
        return (
            "Using the built-in seed index. Configure a generated Unreal API index "
            "for production use."
        )
    return "Using configured local API index."
