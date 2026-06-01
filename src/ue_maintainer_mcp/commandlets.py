from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

ALLOWED_COMMANDS = {
    "build",
    "list_tests",
    "run_tests",
    "validate_assets",
    "map_check",
    "cook_dry_run",
    "generate_project_files",
}


def _find_uproject(root: Path) -> Path | None:
    if root.is_file() and root.suffix == ".uproject":
        return root
    candidates = sorted(root.glob("*.uproject"))
    return candidates[0] if candidates else None


def _editor_binary() -> str | None:
    return os.environ.get("UE_EDITOR_CMD") or os.environ.get("UNREAL_EDITOR_CMD")


def _build_command(command: str, project_path: str, args: dict[str, Any] | None) -> list[str]:
    root = Path(project_path).expanduser().resolve()
    uproject = _find_uproject(root)
    project_arg = uproject.as_posix() if uproject else root.as_posix()
    editor = _editor_binary() or "UnrealEditor-Cmd"
    args = args or {}

    if command == "list_tests":
        return [editor, project_arg, "-ExecCmds=Automation List;Quit", "-unattended", "-nop4"]
    if command == "run_tests":
        test_filter = str(args.get("filter", "Project"))
        return [
            editor,
            project_arg,
            f"-ExecCmds=Automation RunTests {test_filter};Quit",
            "-unattended",
            "-nop4",
        ]
    if command == "validate_assets":
        return [editor, project_arg, "-run=DataValidation", "-unattended", "-nop4"]
    if command == "map_check":
        map_name = str(args.get("map", ""))
        return [editor, project_arg, "-run=MapCheck", map_name, "-unattended", "-nop4"]
    if command == "cook_dry_run":
        target_platform = str(args.get("target_platform", "Win64"))
        return [
            editor,
            project_arg,
            "-run=Cook",
            f"-TargetPlatform={target_platform}",
            "-iterate",
            "-unattended",
            "-nop4",
        ]
    if command == "generate_project_files":
        return [editor, project_arg, "-projectfiles", "-unattended", "-nop4"]
    if command == "build":
        target = str(args.get("target", "Editor"))
        platform = str(args.get("platform", "Win64"))
        configuration = str(args.get("configuration", "Development"))
        return [
            editor,
            project_arg,
            "-run=BuildCookRun",
            f"-target={target}",
            f"-platform={platform}",
            f"-configuration={configuration}",
            "-nocompileeditor",
        ]
    raise ValueError(f"Unsupported command: {command}")


def run_unreal_commandlet(
    command: str,
    project_path: str,
    args: dict[str, Any] | None = None,
    dry_run: bool = True,
    timeout_seconds: int = 1800,
) -> dict[str, Any]:
    if command not in ALLOWED_COMMANDS:
        return {
            "status": "blocked",
            "command": command,
            "error": f"Command must be one of: {', '.join(sorted(ALLOWED_COMMANDS))}",
        }

    argv = _build_command(command, project_path, args)
    execution_enabled = os.environ.get("UE_MAINTAINER_ALLOW_COMMANDS") == "1"
    if dry_run or not execution_enabled:
        return {
            "status": "dry_run" if dry_run else "blocked",
            "command": command,
            "argv": argv,
            "note": (
                "Set UE_MAINTAINER_ALLOW_COMMANDS=1 and dry_run=false to execute."
                if not dry_run
                else "Dry run only; command was not executed."
            ),
        }

    completed = subprocess.run(
        argv,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_seconds,
    )
    return {
        "status": "pass" if completed.returncode == 0 else "fail",
        "command": command,
        "argv": argv,
        "exit_code": completed.returncode,
        "stdout_tail": completed.stdout[-4000:],
        "stderr_tail": completed.stderr[-4000:],
    }
