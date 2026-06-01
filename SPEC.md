# ue-maintainer-mcp Specification

Date: 2026-06-01
Status: Locked for MVP planning
Research basis: `research/unreal-mcp-landscape.md`

## Product Positioning

`ue-maintainer-mcp` is a read-first MCP server for maintainers of Unreal Engine open-source projects.

It helps AI coding agents review Unreal pull requests, understand project impact, run safe headless validation, inspect asset dependencies, triage logs, and prepare release preflight reports without granting unrestricted Unreal Editor control by default.

## Why This Exists

The Unreal MCP ecosystem already has many editor-control projects: actor spawning, Blueprint graph editing, material authoring, level building, Niagara/GAS/animation manipulation, and in-editor AI chat. Competing on "more Unreal Editor actions" is unlikely to stand out, especially as Unreal 5.8-era native MCP support appears to be emerging.

The open gap is maintainer automation:

- Which files, modules, Blueprints, assets, tests, and release checks are affected by this PR?
- Which Unreal commandlets or automation tests should run?
- Did a change break asset references, API usage, packaging, or config?
- Can an AI reviewer produce a grounded, structured report without full editor write access?

This aligns with OpenAI Codex for Open Source because the program explicitly values PR review, maintainer automation, release workflows, and other core OSS work.

## Target Users

Primary users:

- Maintainers of public Unreal Engine plugins, samples, tools, and gameplay frameworks.
- Small OSS teams that need PR triage and release confidence but cannot run heavyweight review infrastructure.
- AI coding agent users working in Codex, Claude Code, Cursor, VS Code, Cline, or other MCP-capable tools.

Secondary users:

- Unreal plugin authors who want safe project insight without exposing the full editor.
- CI maintainers who want machine-readable Unreal validation reports.

## Non-Goals

For the MVP, this project will not compete with full-control editor MCPs.

- No arbitrary Python execution.
- No arbitrary console command execution.
- No actor spawning, level authoring, or procedural scene generation.
- No Blueprint graph mutation.
- No material/Niagara/animation authoring.
- No always-on network server by default.
- No destructive write actions unless explicitly added after the MVP with an allowlist and audit trail.

## Design Principles

1. Read-first by default.
2. Headless-first where possible; do not require a running Unreal Editor for basic analysis.
3. Structured output first; every tool returns JSON suitable for agents and CI.
4. Human-reviewable reports; every high-level report should also emit Markdown.
5. Small, stable tool surface; avoid hundreds of top-level MCP tools.
6. Security before convenience; no broad script execution as a shortcut.
7. Unreal-aware, not Unreal-invasive; start with repo/project metadata, logs, diffs, commandlets, and optional adapters.

## MVP Tool Surface

The MVP started with eight top-level MCP tools. The current high-signal surface adds compact
index and changed-area query tools so agents do not need to consume huge raw reports.

### 0. `project_index`

Purpose:

- Build a compact reusable project index for repeated agent queries.

Inputs:

- `project_path`: optional path to `.uproject` or project root.
- `include_content`: boolean, default true.
- `include_changed_areas`: boolean, default true.

Outputs:

- Project identity and engine version.
- Module inventory.
- Plugin inventory.
- Content area inventory.
- Compact changed-area summary.

### 1. `project_snapshot`

Purpose:

- Summarize a UE project for an AI agent before any review or command execution.

Inputs:

- `project_path`: optional path to `.uproject` or project root.
- `include_plugins`: boolean, default true.
- `include_modules`: boolean, default true.
- `include_config`: boolean, default true.

Outputs:

- UE version or `EngineAssociation`.
- Project name.
- Modules from `.uproject`, `*.Build.cs`, `*.Target.cs`.
- Enabled plugins and plugin source: engine, project, marketplace, unknown.
- Key config files and sections.
- Detected test, source, content, and plugin directories.
- Warnings for unusual structure.

### 2. `diff_impact`

Purpose:

- Analyze a Git diff or PR diff and estimate Unreal-specific blast radius.

Inputs:

- `base_ref`: optional Git ref.
- `head_ref`: optional Git ref.
- `diff_text`: optional raw diff.
- `detail_level`: `summary | standard | full`, default `standard`.

Outputs:

- Changed files grouped by source, config, content, plugin, build script, docs, CI.
- Affected modules/plugins.
- API or include-path risk hints.
- Asset/reference risk hints.
- Suggested tests and commandlets.

### 2a. `changed_area_summary`

Purpose:

- Group changed files into compact source/content/plugin/config areas.
- Avoid flooding agents with one repeated warning per asset.

Outputs:

- Changed file count.
- Affected modules/plugins.
- Changed areas with category counts, status counts, examples, and suggested focus.
- Confidence level per finding.

### 3. `asset_dependency_audit`

Purpose:

- Detect asset-level maintenance risks.

Inputs:

- `paths`: optional asset paths or filesystem paths.
- `mode`: `references | redirectors | missing | unused | circular | all`, default `all`.
- `project_path`: optional project root.

Outputs:

- Dependencies and referencers where available.
- Redirector candidates.
- Missing or suspicious soft references.
- Circular dependency chains.
- Unused asset candidates with confidence.
- Suggested remediation, never auto-delete.

Implementation note:

- MVP may begin with filesystem and exported Asset Registry data.
- Optional editor/commandlet adapter can improve fidelity later.

### 4. `api_lookup`

Purpose:

- Provide version-aware Unreal C++ API lookup to prevent hallucinated signatures and wrong include paths.

Inputs:

- `query`: class, function, macro, module, or include query.
- `unreal_version`: optional, fallback from project.
- `lookup_type`: `search | signature | include | deprecation | class | module`.

Outputs:

- Matching APIs.
- Signature and owning class/module.
- Include path.
- Deprecation warning and replacement if known.
- Source/version confidence.

Implementation note:

- MVP can use local indexed docs or an adapter inspired by `unreal-api-mcp`.
- The tool must not require a full Unreal source checkout.

### 5. `run_unreal_commandlet`

Purpose:

- Run safe, allowlisted headless Unreal validation commands.

Inputs:

- `command`: `build | list_tests | run_tests | validate_assets | map_check | cook_dry_run | generate_project_files`.
- `project_path`: required unless configured.
- `args`: structured command-specific parameters.
- `dry_run`: boolean, default false.

Outputs:

- Normalized status.
- Exit code.
- Command summary.
- Parsed errors/warnings.
- Log file resource links.
- Suggested next action.

Security:

- Commands are allowlisted.
- Raw shell strings are not accepted.
- Destructive packaging/deploy/publish operations are excluded from MVP.

### 6. `triage_unreal_logs`

Purpose:

- Convert noisy Unreal logs into actionable review context.

Inputs:

- `log_path`: file or directory.
- `category`: `build | automation | cook | editor | crash | all`, default `all`.
- `max_findings`: default 50.

Outputs:

- Grouped errors and warnings.
- Build/compiler failures.
- Blueprint compile failures.
- Asset load/save/reference warnings.
- Automation test failures.
- Crash hints and callstack summary.
- File/resource links.

### 7. `release_preflight`

Purpose:

- Aggregate project health checks before tagging or publishing a release.

Inputs:

- `project_path`: required unless configured.
- `profile`: `plugin | game | sample | library`, default `plugin`.
- `checks`: optional list of checks.

Outputs:

- JSON report.
- Markdown report.
- Required/pass/warn/fail status per check.
- Blockers and recommended fixes.
- Evidence links to logs and tool outputs.

Initial checks:

- Project snapshot.
- Plugin descriptor sanity.
- Build scripts sanity.
- Config sanity.
- API lookup risk from changed files.
- Asset dependency audit.
- Optional build/test/cook dry-run if configured.

### 8. `review_report`

Purpose:

- Produce a PR-review-ready report from prior tool outputs.

Inputs:

- `source`: `current_git_diff | supplied_findings`.
- `format`: `markdown | json | both`, default `both`.
- `tone`: `strict | balanced | concise`, default `balanced`.

Outputs:

- Blocking issues.
- Warnings.
- Suggestions.
- Suggested tests.
- Confidence and evidence per finding.

## MCP Surface Pattern

The MVP should keep top-level tool count small. It should not expose one tool per Unreal action.

Preferred patterns:

- Eight top-level tools for the MVP.
- Each tool has explicit JSON Schema input.
- Each result includes `structuredContent`.
- Markdown reports are returned as text content and optionally written to a local report file.
- Long-running commands should stream progress if the chosen SDK/transport supports it.

## Architecture

### Phase 1: Local Read-Only Core

No Unreal plugin required.

Components:

- MCP server over stdio.
- Project parser for `.uproject`, `.uplugin`, `*.Build.cs`, `*.Target.cs`, `.ini`.
- Git diff analyzer.
- Log parser.
- Report generator.
- Optional local API index cache.

Benefits:

- Works in Codex and CI.
- Lower security risk.
- Useful even when Unreal Editor is unavailable.
- Faster path to a credible open-source repo.

### Phase 2: Headless Unreal Adapter

Adds controlled Unreal binary invocation.

Components:

- Unreal path detection.
- `UnrealEditor-Cmd` and AutomationTool runner.
- Command allowlist.
- Log normalization.
- GitHub Actions examples.

### Phase 3: Optional Editor Adapter

Only if needed for higher-fidelity asset/Blueprint metadata.

Possible adapters:

- Remote Control API read-only inspection.
- Commandlet that exports Asset Registry / Blueprint metadata.
- Minimal UE plugin for read-only metadata export.

Constraint:

- Editor adapter remains optional and disabled by default.

## Security Model

Default posture:

- Local stdio transport.
- Read-only tools enabled.
- No arbitrary code execution.
- No raw shell command input.
- No network listener unless explicitly configured.

Command execution:

- Allowlisted command enum only.
- Structured arguments only.
- Dry-run support.
- Audit log with timestamp, tool, input summary, command summary, exit code, and output paths.

Sensitive data:

- Do not include secrets from config files.
- Redact known secret-like keys.
- Report redactions explicitly.

## Validation Strategy

Unit tests:

- `.uproject` parsing.
- `.uplugin` parsing.
- Build.cs/Target.cs discovery.
- INI section parsing.
- Git diff classification.
- Log parsing fixtures.
- Report generation snapshots.

Integration tests:

- Sample Unreal plugin project.
- Sample log corpus.
- Sample PR diff corpus.
- Optional commandlet dry-run with mocked Unreal binary.

CI:

- Lint.
- Unit tests.
- Fixture tests.
- Package smoke test.
- MCP tool schema snapshot.

## Public Repo Readiness Checklist

Before applying to Codex for Open Source:

- `README.md` with quickstart.
- `SPEC.md` with fixed MVP.
- `SECURITY.md` with threat model and safe defaults.
- `CONTRIBUTING.md`.
- OSS license, preferably Apache-2.0 or MIT.
- Example GitHub Action.
- Example reports under `examples/reports/`.
- Demo PR analysis against at least one real or sample Unreal project.
- Issue templates for bug report, feature request, false positive.

## Milestones

### Milestone 0: Repository Foundation

- Add license, README, SPEC, SECURITY, CONTRIBUTING.
- Choose implementation language and package manager.
- Add basic MCP server skeleton.

### Milestone 1: Read-Only Context

- Implement `project_snapshot`.
- Implement config and module/plugin detection.
- Add fixtures and tests.

### Milestone 2: PR Review Core

- Implement `diff_impact`.
- Implement `triage_unreal_logs`.
- Implement `review_report`.

### Milestone 3: Unreal-Aware Validation

- Implement `run_unreal_commandlet` with dry-run and mock mode.
- Implement `release_preflight`.
- Add GitHub Actions example.

### Milestone 4: Asset/API Intelligence

- Implement `api_lookup`.
- Implement `asset_dependency_audit`.
- Add optional export/import path for Asset Registry data.

## Final Spec Decision

The MVP is not a general Unreal Editor control MCP.

The MVP is a maintainer automation MCP that makes AI agents better at reviewing and validating Unreal Engine repositories safely.

This is the core differentiation and should not be diluted during the first implementation pass.
