# ue-maintainer-mcp

Read-first MCP server for Unreal Engine open-source maintainers.

`ue-maintainer-mcp` helps AI coding agents review Unreal pull requests, understand project impact, inspect asset dependency risks, triage logs, and prepare release preflight reports without granting unrestricted Unreal Editor control by default.

## Why This Project

Most Unreal MCP projects focus on direct editor control: spawning actors, editing Blueprints, generating levels, or authoring assets. This project focuses on maintainer automation instead:

- PR impact analysis.
- Unreal project/module/plugin snapshots.
- Safe headless commandlet planning.
- Unreal log triage.
- Asset dependency risk scans.
- Release preflight reports.

The first implementation is intentionally read-first and headless-first. A running Unreal Editor is not required for the core analysis tools.

## Install

```powershell
uv sync --extra dev
```

## Run The MCP Server

```powershell
uv run ue-maintainer-mcp serve
```

The server uses stdio transport by default for local MCP clients.

## Try The CLI

```powershell
uv run ue-maintainer-mcp project-snapshot tests/fixtures/sample_project
uv run ue-maintainer-mcp diff-impact --diff-file tests/fixtures/sample.diff --project-path tests/fixtures/sample_project
uv run ue-maintainer-mcp triage-logs tests/fixtures/logs
uv run ue-maintainer-mcp release-preflight tests/fixtures/sample_project
```

## MCP Tools

- `project_snapshot`: summarize `.uproject`, modules, plugins, config, and directory structure.
- `diff_impact`: classify Unreal-specific PR changes and suggest checks.
- `asset_dependency_audit`: find low-risk asset dependency signals from read-only scans.
- `api_lookup`: query a local Unreal API index, with a small seed index included.
- `run_unreal_commandlet`: build safe allowlisted commandlet invocations.
- `triage_unreal_logs`: convert Unreal logs into actionable findings.
- `release_preflight`: aggregate maintainer checks into JSON and Markdown.
- `review_report`: generate a PR-review-ready report.

## Safety Defaults

- Local stdio transport by default.
- Read-only project analysis by default.
- No arbitrary Python execution.
- No raw shell command input.
- Unreal commandlets are allowlisted and dry-run by default.
- Actual command execution requires `UE_MAINTAINER_ALLOW_COMMANDS=1` plus `dry_run=false`.
- Secret-like config keys are redacted from snapshots.

## Development

```powershell
uv run pytest
uv run ruff check .
```

## Roadmap

See [SPEC.md](SPEC.md) for the locked MVP scope and milestone plan.

For broader product direction across indie-to-AAA Unreal projects, see
[Universal Unreal Maintainer Opportunities](research/universal-unreal-maintainer-opportunities.md).
