# Contributing

Thanks for helping make Unreal Engine open-source maintenance easier.

## Development Setup

```powershell
uv sync --extra dev
uv run pytest
uv run ruff check .
```

## Scope

The MVP is a maintainer automation MCP, not a general editor-control MCP. Please keep early contributions aligned with:

- read-only project analysis,
- PR review automation,
- log triage,
- asset dependency auditing,
- commandlet orchestration with strict allowlists,
- release preflight reports.

Avoid adding arbitrary Python execution, unrestricted shell commands, broad Blueprint mutation, or scene-authoring tools to the MVP.

## Pull Requests

Include tests for parser, report, or command behavior. When adding a tool, update `SPEC.md`, `README.md`, and the MCP schema tests.
