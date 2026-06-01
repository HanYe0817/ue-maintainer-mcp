# Universal Unreal Maintainer Opportunities

Date: 2026-06-02
Purpose: Identify improvements that make `ue-maintainer-mcp` useful across Unreal projects, from solo indie games to AAA productions.

## Thesis

The current MVP proves that the server can inspect a real Unreal project, but much of the first version can be recreated by an agent with ad hoc CLI scripts. The project becomes meaningfully valuable when it provides durable Unreal-specific knowledge that is expensive to rebuild on every turn:

- a persistent project index,
- Asset Registry-backed dependency intelligence,
- baseline-aware log and validation comparison,
- normalized AutomationTool, BuildGraph, Gauntlet, cook, and test results,
- compact query tools instead of huge JSON dumps,
- role-aware reports for programmers, tech artists, producers, QA, and CI.

The product should become a "maintenance intelligence layer" for Unreal projects, not a wrapper around simple shell commands.

## What Is Too Generic

These are useful but not strong enough as flagship MCP features:

- listing changed files,
- dumping `.uproject` and `.uplugin` JSON,
- regex-only log scanning,
- broad "this asset changed, run validation" messages,
- dry-run command strings,
- huge raw reports that an agent must summarize again.

Keep them as foundations, but do not treat them as the main value.

## Universal Pain Points

### 1. Asset Graph Truth

Works for:

- indie projects with loose Content folders,
- marketplace plugins,
- AA/AAA projects with primary assets, DLC, live-service content, and platform-specific chunks.

High-value questions:

- Which changed assets are reachable from shipped maps or primary assets?
- Which deleted assets still have hard or soft referencers?
- Which redirectors remain in changed folders?
- Which primary assets or bundles changed?
- Which assets are editor-only but reachable by runtime content?
- Which assets will increase cook or package size?
- Which assets create circular dependencies across plugin or feature boundaries?

MCP shape:

- `export_asset_registry`
- `asset_referencers`
- `changed_asset_reachability`
- `redirector_audit`
- `primary_asset_audit`
- `cook_reachability_report`

Why MCP-specific:

The server can cache an Asset Registry graph and answer compact queries. Rebuilding this every prompt with ad hoc scripts is expensive and unreliable.

### 2. Data Validation as Rule Packs

Works for:

- artists checking naming and folder rules,
- programmers enforcing data contracts,
- producers tracking release blockers,
- CI catching mistakes before review.

High-value questions:

- Did this PR introduce invalid assets?
- Are naming, folder, dependency, texture, material, and platform budget rules satisfied?
- Which findings are new versus known baseline debt?
- Which rule owner should review this?

MCP shape:

- `run_data_validation`
- `validation_baseline_compare`
- `validation_rule_inventory`
- `validation_report_by_owner`

Why MCP-specific:

Rules and suppressions can become stable project knowledge. The MCP can produce small "new blockers only" reports instead of flooding the agent with old warnings.

### 3. Change Impact Beyond Git Diff

Works for:

- code-heavy gameplay projects,
- Blueprint-heavy indie teams,
- plugin ecosystems,
- large modular GameFeature projects.

High-value questions:

- Does a C++ header change affect public API or only private implementation?
- Does a plugin/module dependency change violate runtime/editor boundaries?
- Which Blueprints derive from a changed native class?
- Which maps, primary assets, tests, and cook targets are affected?
- Does a config change alter input, online, packaging, Asset Manager, DDC, rendering, or platform behavior?

MCP shape:

- `changed_area_summary`
- `native_class_impact`
- `blueprint_derived_class_impact`
- `module_boundary_audit`
- `config_impact`
- `test_selection`

Why MCP-specific:

The valuable part is not reading `git diff`; it is joining the diff with Unreal metadata, class hierarchies, plugin descriptors, Asset Registry data, and test history.

### 4. Build, Cook, Test, Package Orchestration

Works for:

- solo developers who need simple smoke tests,
- CI maintainers,
- console/mobile/PC teams,
- AAA teams with build farms.

High-value questions:

- What is the smallest safe validation set for this change?
- Did build, cook, Data Validation, Automation tests, or Gauntlet tests fail?
- Is this failure new, flaky, platform-specific, or already known?
- Which log lines are the root cause?
- Which artifact should an agent inspect next?

MCP shape:

- `run_build`
- `run_cook`
- `run_automation_tests`
- `run_gauntlet`
- `parse_uat_report`
- `test_history_compare`
- `artifact_index`

Why MCP-specific:

Unreal command outputs are large and noisy. A durable tool can normalize them into stable schemas and attach evidence links instead of pushing megabytes into the model context.

### 5. Performance and Budget Intelligence

Works for:

- mobile and Switch-like constrained projects,
- VR projects,
- open-world projects,
- AAA live builds with strict budgets.

High-value questions:

- Did this PR increase texture memory, shader permutations, cooked size, load time, or map actor count?
- Did a trace show frame-time, animation, networking, GC, loading, or asset streaming regressions?
- Which assets or systems own the budget increase?

MCP shape:

- `asset_budget_diff`
- `shader_permutation_audit`
- `package_size_diff`
- `insights_trace_summary`
- `map_complexity_report`
- `platform_budget_report`

Why MCP-specific:

The MCP can store baselines and compare builds over time. This is hard for ad hoc CLI scripts unless the agent recreates a mini telemetry system.

### 6. DDC, Shader, and Cook Cost Advisor

Works for:

- remote indie collaborators,
- studios with shared DDC,
- CI machines,
- content-heavy games.

High-value questions:

- Is shared DDC configured?
- Are DDC paths accidentally inside the workspace?
- Did this branch introduce a shader or cook explosion?
- Are CI machines rebuilding data that should be cached?

MCP shape:

- `ddc_config_audit`
- `shader_compile_risk`
- `cook_cost_estimate`
- `ci_cache_advice`

Why MCP-specific:

This is operational knowledge. The tool can remember environment, branches, and prior build metrics.

### 7. Source Control and Binary Asset Hygiene

Works for:

- Git LFS projects,
- Perforce teams,
- asset-heavy teams,
- marketplace/plugin authors.

High-value questions:

- Are binary assets tracked by LFS or Perforce typemap rules?
- Are generated folders or DDC accidentally tracked?
- Are lock-sensitive assets modified by multiple branches?
- Are large files added without review?

MCP shape:

- `source_control_hygiene`
- `large_file_audit`
- `lfs_or_typemap_audit`
- `generated_file_audit`
- `asset_lock_risk`

Why MCP-specific:

Binary source-control failures are costly and easy to miss. This is useful across every genre and team size.

### 8. Platform Readiness Matrix

Works for:

- PC-only indies,
- mobile teams,
- console submissions,
- cross-platform AAA projects.

High-value questions:

- Which platforms are configured?
- Which platform configs changed?
- Which assets or plugins are unsupported on target platforms?
- Which cook/test/package checks must run per platform?

MCP shape:

- `platform_matrix`
- `platform_config_diff`
- `platform_plugin_compatibility`
- `cook_target_plan`

Why MCP-specific:

The MCP can produce a compact matrix and route only relevant platform checks.

### 9. Role-Aware Review Reports

Works for:

- small teams where one person wears all hats,
- AAA teams with separate gameplay, rendering, QA, tech art, build, and production owners.

High-value questions:

- What should a programmer review?
- What should a tech artist validate?
- What should QA retest?
- What should production consider a release blocker?

MCP shape:

- `review_report(role="programmer|tech_artist|qa|producer|build_engineer")`
- `owner_routing`
- `risk_digest`

Why MCP-specific:

A good MCP should not merely output facts; it should route them to the right maintainer workflow.

## Genre Packs

The core should stay genre-neutral, but optional "risk profiles" can make the reports feel smarter.

### Multiplayer / Live Service

- replicated property and RPC changes,
- dedicated server cook/build checks,
- online subsystem config changes,
- net driver config,
- matchmaking/session config,
- version compatibility and save/profile migration.

### Open World / Streaming

- world partition and data layer changes,
- HLOD/Nanite/Lumen risk,
- streaming cell cook reachability,
- large map load-time risk,
- foliage/landscape asset budget changes.

### Mobile / Low-Spec

- texture format and memory budgets,
- shader permutation risk,
- package size diff,
- platform plugin compatibility,
- device smoke-test matrix.

### VR / XR

- frame-time budget risk,
- input mapping and controller profile changes,
- stereo rendering settings,
- latency-sensitive plugin/config changes.

### Narrative / UI-Heavy

- localization key coverage,
- text asset changes,
- widget dependency graph,
- input/navigation regression,
- save-game/schema compatibility.

### Combat / Action / RPG

- Gameplay Ability System tag and ability changes,
- animation montage/notifies,
- collision/profile changes,
- attribute/effect data assets,
- AI behavior tree/blackboard changes.

These packs should be optional overlays on top of the same core index, not separate products.

## Best Next Features

### P0: Signal Quality Pass

Goal: Make existing output worth reading.

- Group repeated asset warnings into changed-area summaries.
- Add `--max-findings`, severity filters, and report compaction.
- Exclude known noisy logs such as CEF and launcher logs by default.
- Prefer latest project/editor/automation logs over backup logs.
- Add baseline/suppression files.
- Return "new blockers only" by default.

### P1: Unreal Metadata Exporter

Goal: Replace guesses with Unreal truth.

- Add a commandlet or optional editor plugin that exports:
  - Asset Registry dependencies and referencers,
  - redirectors,
  - primary asset ids and bundles,
  - Blueprint generated class and native parent,
  - maps and world partition metadata where available.
- Cache the export as a project index.
- Add compact query tools over the index.

### P2: Validation Runner

Goal: Produce evidence, not recommendations.

- Run Data Validation through `UnrealEditor-Cmd`.
- Run selected Automation tests.
- Parse Automation reports.
- Parse UAT and cook logs.
- Emit normalized JSON plus concise Markdown.

### P3: BuildGraph / Gauntlet Integration

Goal: Serve larger teams.

- Discover BuildGraph scripts.
- Run named validation nodes.
- Support Gauntlet smoke tests and multi-process test summaries.
- Attach artifacts and root-cause summaries.

### P4: Performance and Operations Intelligence

Goal: Become valuable to production and build teams.

- DDC config audit.
- package/cook size diff,
- shader compile risk,
- Insights trace summary,
- platform budget matrix.

## Suggested Public Positioning

Avoid:

> "An MCP that lets AI control Unreal."

Prefer:

> "A maintenance intelligence MCP for Unreal projects. It turns Unreal metadata, asset graphs, validation runs, logs, tests, cook reports, and platform budgets into compact evidence that AI coding agents and maintainers can use safely."

## Sources

- Asset Management in Unreal Engine: https://dev.epicgames.com/documentation/ar-ar/unreal-engine/asset-management-in-unreal-engine
- Data Assets in Unreal Engine: https://dev.epicgames.com/documentation/en-us/unreal-engine/data-assets-in-unreal-engine
- Data Validation in Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/data-validation-in-unreal-engine
- DataValidation API: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Plugins/DataValidation
- Write C++ Tests in Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine
- Gauntlet Automation Framework Overview: https://dev.epicgames.com/documentation/unreal-engine/gauntlet-automation-framework-overview-in-unreal-engine
- Running Gauntlet Tests: https://dev.epicgames.com/documentation/unreal-engine/running-gauntlet-tests-in-unreal-engine
- BuildGraph for Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/buildgraph-for-unreal-engine
- Unreal Automation Tool: https://dev.epicgames.com/documentation/unreal-engine/unreal-automation-tool-for-unreal-engine
- Cooking Content in Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/cooking-content-in-unreal-engine
- Using Derived Data Cache: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-derived-data-cache-in-unreal-engine
- Unreal Insights: https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-insights-in-unreal-engine
