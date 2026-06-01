# Unreal MCP / AI Plugin Landscape Research

Date: 2026-06-01
Purpose: OpenAI Codex for Open Source 지원을 염두에 둔 Unreal Engine MCP 프로젝트 리서치와 스펙 고정.

## Executive Summary

Unreal MCP 생태계는 이미 "AI가 Unreal Editor를 직접 조작한다"는 방향에서 빠르게 포화되고 있다. 특히 full-control MCP, native C++ plugin, Python bridge, in-editor chat, LLM/GenAI runtime plugin까지 다양한 접근이 있다. 단순히 actor spawn, Blueprint edit, material edit, level authoring을 제공하는 프로젝트로는 차별화가 어렵다.

우리 프로젝트는 "Unreal Editor 자동 조작" 자체보다 "Unreal 오픈소스 maintainer workflow"에 초점을 맞춰야 한다. 즉 PR impact analysis, headless build/test/cook, asset dependency review, API/signature lookup, log triage, release preflight, security-safe read-only defaults를 제공하는 `ue-maintainer-mcp` 포지션이 가장 유리하다.

## Program Fit

OpenAI Codex for Open Source는 open-source maintainers가 API credits, 6개월 ChatGPT Pro with Codex, Codex Security를 신청할 수 있는 프로그램이다. 특히 API credits는 PR review, maintainer automation, release workflows, other core OSS work에 Codex를 쓰는 프로젝트를 대상으로 한다.

Implication: "새로운 Unreal MCP를 만들었다"보다 "Unreal 오픈소스 프로젝트의 PR 리뷰/릴리스 검증/유지보수 자동화를 실제로 줄인다"는 증거가 중요하다.

## Landscape Map

### A. Full-Control Editor MCP

| Project | Signals | Architecture | Strength | Weakness / Gap |
| --- | ---: | --- | --- | --- |
| chongdashu/unreal-mcp | 1.9k stars | C++ UE plugin + Python FastMCP over TCP | 초기 대표 프로젝트, actor/BP/graph/editor control | experimental, unstable warning, production use not recommended |
| ChiR24/Unreal_mcp | 667 stars | C++ Automation Bridge + TypeScript bridge or native HTTP/SSE | UE 5.0-5.8, broad editor automation, auth/safety/rate limit | broad coverage competition; maintainer workflow는 일부 기능 중 하나 |
| db-lyon/ue-mcp | 120 stars | TypeScript MCP + C++ bridge via WebSocket | 21 tools, 513+ actions, YAML flow engine, Codex config support | large surface; direct editor authoring 중심 |
| tumourlove/monolith | 138 stars | Native C++ plugin, zero Python | 1,387 actions, namespace-dispatch, offline indexes, risk/pipeline concepts | high complexity; UE 5.7 focused |
| remiphilippe/mcp-unreal | 38 stars | Single Go binary + headless exec + RC API + plugin | headless build/test/cook, doc index, editor tools | closest to our direction; still "control UE project" broader than OSS maintainer suite |
| flopperam/unreal-engine-mcp | 988 stars | Local Python MCP + C++ plugin; hosted service option | world-building, Blueprint tools, autonomous agent story | hosted/pro product angle; not OSS maintainer-specific |

### B. Lightweight Bridge / Remote API

| Project | Signals | Architecture | Strength | Weakness / Gap |
| --- | ---: | --- | --- | --- |
| runreal/unreal-mcp | 102 stars | No custom UE plugin; Python Remote Execution | quick setup, full UE Python API, low C++ burden | agents get full editor access; fewer guardrails |
| runeape-sats/unreal-mcp | 45 stars | Python + UE Remote Control API | simple scene manipulation and Remote Control calls | early-alpha feel; limited maintainer/CI value |
| edi3on/py-ue5-mcp-server | 8 stars | Python FastMCP + Remote Control API | Blueprint actor interaction, scene manipulation | prototype scale |
| gingerol/UnrealEngine-ai-mcp | 4 stars | Python support + natural language bridge | BP, actors, UMG, settings | low adoption |

### C. In-Editor AI / Agent Plugins

| Project | Signals | Architecture | Strength | Weakness / Gap |
| --- | ---: | --- | --- | --- |
| Natfii/UnrealClaude | 651 stars | C++ editor plugin + Claude Code CLI + MCP bridge | in-editor chat, 20+ tools, UE 5.7 context, project-aware | tied to Claude Code auth and editor workflow |
| kevinpbuckley/VibeUE | 217 stars | Python-first services + in-editor chat + MCP | 31 services, 1049 methods, 34 lazy-loaded skills, external IDE support | requires VibeUE API key; broad authoring not maintainer-specific |
| ClaudeUnreal | commercial | C++ handler + bridge + Python MCP + `cu` CLI | 380 commands, embedded terminal, autonomous loop | paid/FAB, Claude-centric |
| UECortex | low stars | Native C++ plugin with embedded MCP server | 139 pure C++ tools, no Python/Node dependency | immature public signal |
| Rekall UE | commercial/new | Native MCP server | UE 5.7/5.8 Preview authoring focus | commercial/new, unclear OSS path |

### D. LLM / GenAI Runtime Plugins with MCP Hooks

| Project | Signals | Architecture | Strength | Weakness / Gap |
| --- | ---: | --- | --- | --- |
| prajwalshettydev/UnrealGenAISupport | 596 stars | UE plugin for LLM/GenAI APIs + MCP | many providers, NPC AI, 3D gen, TTS, MCP support | free plugin MCP not actively developed per README |
| oakisnotree Generative AI Integration Plugin | beta/commercial | UE plugin; OpenAI Responses API, schema, tools, MCP server | strong OpenAI alignment, UClass schema/tool generation | runtime/agent framework, not OSS maintainer automation |
| LLM_Connect | low-medium | Blueprint nodes for GPT/Gemini/Claude/Ollama | easy runtime LLM calls from Blueprints | not MCP-centered; gameplay integration rather than editor maintenance |

### E. Knowledge / Analysis MCPs

| Project | Signals | Architecture | Strength | Weakness / Gap |
| --- | ---: | --- | --- | --- |
| Codeturion/unreal-api-mcp | 81 stars | Versioned SQLite DB, no UE install required | accurate UE API signatures, include paths, deprecation warnings | API docs only; no project/asset/CI workflow |
| pirua-game/gdep | 48 stars | CLI + MCP + web UI | UE/Unity codebase graph, impact/risk, C++ to Blueprint traces, unused assets | broad game-code analysis; not Unreal CI/release preflight-specific |

## Key Patterns

1. Tool-surface explosion is a real problem. Monolith explicitly argues against registering hundreds/thousands of tools and uses namespace dispatch plus discovery/guide tools.
2. Safety is uneven. Some projects expose raw Python execution, console commands, or full editor access. MCP itself recommends human-in-the-loop for tool invocation.
3. The strongest "developer trust" projects include versioned docs, typed schemas, clear setup, logs, tests, and security notes.
4. The market is moving toward native/official Unreal MCP support around UE 5.8, so competing on basic editor coverage is risky.
5. The gap is not "can AI spawn a cube?" but "can AI safely review, test, and maintain a serious Unreal repo?"

## Proposed Differentiated Spec: `ue-maintainer-mcp`

Positioning:

> A read-first MCP server for maintainers of Unreal Engine open-source projects. It gives AI coding agents reliable project context, impact analysis, test/build orchestration, asset dependency review, and release preflight reports without giving unrestricted editor write access by default.

### MVP Tools

1. `project_snapshot`
   - Reads `.uproject`, modules, plugins, targets, Build.cs, config, UE version.
   - Output: structured JSON summary and resource links.

2. `diff_impact`
   - Reads Git diff or PR diff.
   - Maps changed C++/Blueprint/config/assets to modules, dependencies, likely test scope, and risk.

3. `asset_dependency_audit`
   - Finds referencers/dependencies, redirectors, missing soft references, circular asset chains, unused assets.

4. `api_lookup`
   - Version-aware Unreal API lookup inspired by unreal-api-mcp.
   - Include paths, signatures, deprecations, module names.

5. `run_unreal_commandlet`
   - Safe allowlisted runner for headless validation commands.
   - Initial allowlist: build, list tests, run tests, data validation, map check, cook dry-run.

6. `triage_unreal_logs`
   - Parses logs into build errors, compile errors, asset warnings, automation failures, crash hints.

7. `release_preflight`
   - Aggregates build/test/cook/asset/config checks into a release-ready Markdown and JSON report.

8. `review_report`
   - Generates PR-review-ready report with blocking/warning/suggestion sections, file references, and confidence.

### Non-Goals for MVP

- No arbitrary Python execution.
- No broad actor spawning / scene authoring.
- No Blueprint graph mutation.
- No autonomous destructive operations.
- No dependence on running full Unreal Editor for read-only project analysis.

### Security Defaults

- Read-only by default.
- Write/destructive commands require explicit allowlist and dry-run where possible.
- No network exposure by default; local stdio first.
- Structured output schemas for every tool.
- Audit log for every tool call that touches filesystem or invokes Unreal binaries.

## Recommended Technical Direction

Phase 1 can be a local TypeScript or Python MCP server with no UE plugin. It should parse project files, Git diffs, logs, and available metadata. This creates immediate OSS maintainer value and avoids fighting every existing editor-control MCP.

Phase 2 can add optional Unreal integration:

- Remote Control API for live editor inspection.
- Commandlet/AutomationTool runner for build/test/cook.
- Optional small UE plugin only if asset registry export or Blueprint metadata cannot be obtained reliably outside editor.

The architecture should stay "read-first core + optional editor adapter".

## OSS Program Narrative

Application framing:

> `ue-maintainer-mcp` helps maintainers of Unreal Engine open-source projects use Codex for PR triage, impact analysis, headless test orchestration, asset dependency review, and release preflight. It keeps write actions off by default, produces structured machine-readable reports, and integrates with GitHub Actions so maintainers can review changes faster without granting agents unrestricted editor control.

Evidence to collect before applying:

- Public GitHub repo with MIT/Apache-2.0 license.
- README quickstart and security model.
- Demo PR showing `diff_impact` and `review_report`.
- GitHub Action that runs `release_preflight`.
- At least one real Unreal sample/open-source project analyzed.
- Issues/discussions from Unreal developers.

## Sources

- OpenAI Codex for Open Source: https://developers.openai.com/community/codex-for-oss
- OpenAI MCP docs: https://developers.openai.com/api/docs/mcp
- MCP Tools specification: https://modelcontextprotocol.io/specification/2025-06-18/server/tools
- chongdashu/unreal-mcp: https://github.com/chongdashu/unreal-mcp
- ChiR24/Unreal_mcp: https://github.com/ChiR24/Unreal_mcp
- db-lyon/ue-mcp: https://github.com/db-lyon/ue-mcp
- tumourlove/monolith: https://github.com/tumourlove/monolith
- remiphilippe/mcp-unreal: https://github.com/remiphilippe/mcp-unreal
- runreal/unreal-mcp: https://github.com/runreal/unreal-mcp
- Natfii/UnrealClaude: https://github.com/Natfii/UnrealClaude
- kevinpbuckley/VibeUE: https://github.com/kevinpbuckley/VibeUE
- prajwalshettydev/UnrealGenAISupport: https://github.com/prajwalshettydev/UnrealGenAISupport
- oakisnotree Generative AI Integration Plugin: https://oakisnotree.com/generative-ai
- Codeturion/unreal-api-mcp: https://github.com/Codeturion/unreal-api-mcp
- pirua-game/gdep: https://github.com/pirua-game/gdep
- UECortex listing: https://mcpmarket.com/server/uecortex
