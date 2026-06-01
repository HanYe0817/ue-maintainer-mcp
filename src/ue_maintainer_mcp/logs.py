from __future__ import annotations

import re
from hashlib import sha1
from pathlib import Path
from typing import Any

ERROR_RE = re.compile(r"\b(error|fatal|ensure condition failed|assertion failed)\b", re.I)
WARNING_RE = re.compile(r"\b(warning|deprecated)\b", re.I)
BLUEPRINT_RE = re.compile(r"\b(blueprint|kismet|compiler results)\b", re.I)
ASSET_RE = re.compile(r"\b(asset|package|redirector|soft object|failed to load)\b", re.I)
AUTOMATION_RE = re.compile(r"\b(automation|functional test|test failed|test completed)\b", re.I)
CRASH_RE = re.compile(r"\b(crash|callstack|exception|access violation)\b", re.I)
NOISY_LOG_NAME_RE = re.compile(r"(cef|unrealversionselector|launcher|crashcontext)", re.I)
NOISY_LINE_RE = re.compile(
    r"(chrome_main_delegate|account_consistency_mode_manager|usb_service_win|media_router|"
    r"sent to detached frame)",
    re.I,
)


def _iter_log_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    if path.is_dir():
        return sorted(p for p in path.rglob("*.log") if p.is_file())
    return []


def _classify_line(line: str) -> str | None:
    if CRASH_RE.search(line):
        return "crash"
    if BLUEPRINT_RE.search(line):
        return "blueprint"
    if ASSET_RE.search(line):
        return "asset"
    if AUTOMATION_RE.search(line):
        return "automation"
    if ERROR_RE.search(line):
        return "error"
    if WARNING_RE.search(line):
        return "warning"
    return None


def _signature(line: str) -> str:
    normalized = re.sub(r"\b0x[0-9a-fA-F]+\b", "0xADDR", line)
    normalized = re.sub(r"\b\d+\b", "N", normalized)
    return sha1(normalized.encode("utf-8", errors="replace")).hexdigest()[:12]


def triage_unreal_logs(
    log_path: str,
    category: str = "all",
    max_findings: int = 50,
    filter_noise: bool = True,
    dedupe: bool = True,
) -> dict[str, Any]:
    path = Path(log_path).expanduser().resolve()
    files = _iter_log_files(path)
    findings: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    ignored_files: list[str] = []
    dedupe_counts: dict[str, int] = {}

    for file in files:
        if filter_noise and NOISY_LOG_NAME_RE.search(file.name):
            ignored_files.append(file.as_posix())
            continue
        try:
            lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as exc:
            findings.append(
                {
                    "category": "error",
                    "file": file.as_posix(),
                    "line": 0,
                    "message": f"Could not read log: {exc}",
                }
            )
            continue
        for index, line in enumerate(lines, start=1):
            if filter_noise and NOISY_LINE_RE.search(line):
                continue
            line_category = _classify_line(line)
            if line_category is None:
                continue
            counts[line_category] = counts.get(line_category, 0) + 1
            if category != "all" and line_category != category:
                continue
            signature = _signature(line)
            dedupe_counts[signature] = dedupe_counts.get(signature, 0) + 1
            if dedupe and dedupe_counts[signature] > 1:
                continue
            if len(findings) >= max_findings:
                continue
            findings.append(
                {
                    "category": line_category,
                    "signature": signature,
                    "file": file.as_posix(),
                    "line": index,
                    "message": line.strip()[:500],
                }
            )

    severity = "pass"
    if counts.get("crash") or counts.get("error"):
        severity = "fail"
    elif counts.get("warning") or counts.get("asset") or counts.get("blueprint"):
        severity = "warn"

    return {
        "status": severity,
        "log_path": path.as_posix(),
        "files_scanned": [file.as_posix() for file in files],
        "files_ignored": ignored_files,
        "counts": counts,
        "deduped_issue_count": len(dedupe_counts),
        "findings": findings,
        "truncated": len(findings) >= max_findings,
        "filters": {"filter_noise": filter_noise, "dedupe": dedupe},
    }
