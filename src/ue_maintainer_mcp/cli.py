from __future__ import annotations

import argparse
import json
from typing import Any

from .api_index import api_lookup
from .assets import asset_dependency_audit
from .commandlets import run_unreal_commandlet
from .diff import changed_area_summary, diff_impact
from .index import project_index
from .logs import triage_unreal_logs
from .project import project_snapshot
from .reports import release_preflight, review_report


def _print_json(data: dict[str, Any]) -> int:
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ue-maintainer-mcp",
        description="Read-first Unreal Engine maintainer MCP server and CLI.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    server = subparsers.add_parser("serve", help="Run the MCP server over stdio.")
    server.set_defaults(handler=lambda _args: _serve())

    snapshot = subparsers.add_parser("project-snapshot", help="Summarize a UE project.")
    snapshot.add_argument("project_path", nargs="?", default=".")
    snapshot.set_defaults(handler=lambda args: _print_json(project_snapshot(args.project_path)))

    index = subparsers.add_parser("project-index", help="Build a compact UE project index.")
    index.add_argument("project_path", nargs="?", default=".")
    index.add_argument("--no-content", action="store_true")
    index.add_argument("--no-changes", action="store_true")
    index.set_defaults(
        handler=lambda args: _print_json(
            project_index(
                args.project_path,
                include_content=not args.no_content,
                include_changed_areas=not args.no_changes,
            )
        )
    )

    impact = subparsers.add_parser("diff-impact", help="Analyze a Git diff.")
    impact.add_argument("--project-path", default=".")
    impact.add_argument("--base-ref")
    impact.add_argument("--head-ref")
    impact.add_argument("--diff-file")
    impact.set_defaults(handler=_diff_impact_handler)

    changed = subparsers.add_parser("changed-areas", help="Summarize changed areas compactly.")
    changed.add_argument("--project-path", default=".")
    changed.add_argument("--base-ref")
    changed.add_argument("--head-ref")
    changed.add_argument("--max-areas", type=int, default=25)
    changed.set_defaults(
        handler=lambda args: _print_json(
            changed_area_summary(
                project_path=args.project_path,
                base_ref=args.base_ref,
                head_ref=args.head_ref,
                max_areas=args.max_areas,
            )
        )
    )

    assets = subparsers.add_parser("asset-audit", help="Scan asset dependency risks.")
    assets.add_argument("project_path", nargs="?", default=".")
    assets.add_argument("--mode", default="all")
    assets.add_argument("--asset-registry-path")
    assets.set_defaults(
        handler=lambda args: _print_json(
            asset_dependency_audit(
                project_path=args.project_path,
                mode=args.mode,
                asset_registry_path=args.asset_registry_path,
            )
        )
    )

    api = subparsers.add_parser("api-lookup", help="Look up Unreal API symbols.")
    api.add_argument("query")
    api.add_argument("--unreal-version")
    api.add_argument("--lookup-type", default="search")
    api.add_argument("--index-path")
    api.set_defaults(
        handler=lambda args: _print_json(
            api_lookup(args.query, args.unreal_version, args.lookup_type, args.index_path)
        )
    )

    commandlet = subparsers.add_parser("commandlet", help="Build or run an allowlisted commandlet.")
    commandlet.add_argument("command")
    commandlet.add_argument("project_path")
    commandlet.add_argument("--execute", action="store_true")
    commandlet.set_defaults(
        handler=lambda args: _print_json(
            run_unreal_commandlet(args.command, args.project_path, dry_run=not args.execute)
        )
    )

    logs = subparsers.add_parser("triage-logs", help="Parse Unreal logs.")
    logs.add_argument("log_path")
    logs.add_argument("--category", default="all")
    logs.add_argument("--max-findings", type=int, default=50)
    logs.add_argument("--no-filter-noise", action="store_true")
    logs.add_argument("--no-dedupe", action="store_true")
    logs.set_defaults(
        handler=lambda args: _print_json(
            triage_unreal_logs(
                args.log_path,
                args.category,
                args.max_findings,
                filter_noise=not args.no_filter_noise,
                dedupe=not args.no_dedupe,
            )
        )
    )

    preflight = subparsers.add_parser("release-preflight", help="Generate a preflight report.")
    preflight.add_argument("project_path")
    preflight.add_argument("--profile", default="plugin")
    preflight.set_defaults(
        handler=lambda args: _print_json(release_preflight(args.project_path, args.profile))
    )

    review = subparsers.add_parser("review-report", help="Generate a PR review report.")
    review.add_argument("--project-path", default=".")
    review.add_argument("--role", default="maintainer")
    review.add_argument("--expanded", action="store_true")
    review.set_defaults(
        handler=lambda args: _print_json(
            review_report(
                project_path=args.project_path,
                role=args.role,
                compact=not args.expanded,
            )
        )
    )

    return parser


def _serve() -> int:
    from .server import main as server_main

    server_main()
    return 0


def _diff_impact_handler(args: argparse.Namespace) -> int:
    diff_text = None
    if args.diff_file:
        with open(args.diff_file, encoding="utf-8") as handle:
            diff_text = handle.read()
    return _print_json(
        diff_impact(
            base_ref=args.base_ref,
            head_ref=args.head_ref,
            diff_text=diff_text,
            project_path=args.project_path,
        )
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.handler(args)
