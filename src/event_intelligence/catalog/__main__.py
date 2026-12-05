"""CLI entrypoint for multi-run catalog, federated search, and audit: ``python -m event_intelligence.catalog``."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from event_intelligence.catalog.audit import audit_catalog
from event_intelligence.catalog.discovery import build_catalog_index
from event_intelligence.catalog.report import (
    generate_catalog_audit_markdown,
    generate_catalog_index_markdown,
    generate_federated_search_markdown,
    write_catalog_audit_artifacts,
    write_catalog_index_artifacts,
)
from event_intelligence.catalog.search import (
    search_catalog_events,
    search_catalog_insights,
    search_catalog_journeys,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for ``python -m event_intelligence.catalog``."""
    parser = argparse.ArgumentParser(
        description=(
            "Discover and index pipeline runs across directories, execute federated "
            "cross-run searches (events, insights, journeys), and audit visual evidence integrity."
        )
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        type=Path,
        default=[Path("outputs/runs")],
        help="One or more run root directories to scan (default: outputs/runs).",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Only inspect direct child run directories rather than recursing into nested trees.",
    )

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--index",
        action="store_true",
        help="Build and display the multi-run catalog index (default mode).",
    )
    mode.add_argument(
        "--search-events",
        action="store_true",
        help="Run a federated event search across all discovered runs.",
    )
    mode.add_argument(
        "--search-insights",
        action="store_true",
        help="Run a federated behavioral insight search across all discovered runs.",
    )
    mode.add_argument(
        "--search-journeys",
        action="store_true",
        help="Run a federated cross-camera journey search across all discovered runs.",
    )
    mode.add_argument(
        "--audit",
        action="store_true",
        help="Audit SQLite schema health and visual evidence file integrity across runs.",
    )

    # Shared / search filters
    parser.add_argument(
        "--run-id",
        dest="run_id_filter",
        default=None,
        help="Case-insensitive substring filter on run_id.",
    )
    parser.add_argument("--event-type", default=None, help="Filter events by type.")
    parser.add_argument(
        "--zone", dest="zone_id", default=None, help="Filter by zone_id."
    )
    parser.add_argument(
        "--camera", dest="camera_id", default=None, help="Filter by camera_id."
    )
    parser.add_argument(
        "--track-id", type=int, default=None, help="Filter events by track_id."
    )
    parser.add_argument(
        "--min-duration",
        type=float,
        default=None,
        help="Filter events with duration_seconds >= value.",
    )
    parser.add_argument(
        "--start-time",
        type=float,
        default=None,
        help="Filter events overlapping >= start_time (seconds).",
    )
    parser.add_argument(
        "--end-time",
        type=float,
        default=None,
        help="Filter events overlapping <= end_time (seconds).",
    )
    parser.add_argument(
        "--has-clip",
        action="store_true",
        help="Only return events that have an associated video_clip_path.",
    )
    parser.add_argument(
        "--insight-type", default=None, help="Filter insights by insight_type."
    )
    parser.add_argument(
        "--severity",
        default=None,
        help="Filter insights by severity (low, medium, high, critical).",
    )
    parser.add_argument(
        "--min-hops",
        type=int,
        default=None,
        help="Filter journeys with hop_count >= value.",
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=None,
        help="Filter journeys with avg_confidence >= value.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of federated search hits to return.",
    )

    # Export & exit gating
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory to write JSON, CSV, and Markdown catalog/audit artifacts.",
    )
    parser.add_argument(
        "--fail-on-issues",
        action="store_true",
        help="Exit with code 2 when --audit detects any failed runs.",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit structured JSON output to stdout instead of Markdown.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the multi-run catalog, federated search, and audit CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    recursive = not args.no_recursive

    if args.search_events:
        report = search_catalog_events(
            args.roots,
            event_type=args.event_type,
            zone_id=args.zone_id,
            camera_id=args.camera_id,
            track_id=args.track_id,
            min_duration=args.min_duration,
            start_time=args.start_time,
            end_time=args.end_time,
            has_clip=args.has_clip,
            run_id_filter=args.run_id_filter,
            limit=args.limit,
            recursive=recursive,
        )
        print(
            json.dumps(report.to_dict(), indent=2)
            if args.as_json
            else generate_federated_search_markdown(report)
        )
        return 0

    if args.search_insights:
        report = search_catalog_insights(
            args.roots,
            insight_type=args.insight_type,
            severity=args.severity,
            zone_id=args.zone_id,
            camera_id=args.camera_id,
            run_id_filter=args.run_id_filter,
            limit=args.limit,
            recursive=recursive,
        )
        print(
            json.dumps(report.to_dict(), indent=2)
            if args.as_json
            else generate_federated_search_markdown(report)
        )
        return 0

    if args.search_journeys:
        report = search_catalog_journeys(
            args.roots,
            camera_id=args.camera_id,
            min_hops=args.min_hops,
            min_confidence=args.min_confidence,
            run_id_filter=args.run_id_filter,
            limit=args.limit,
            recursive=recursive,
        )
        print(
            json.dumps(report.to_dict(), indent=2)
            if args.as_json
            else generate_federated_search_markdown(report)
        )
        return 0

    if args.audit:
        audit = audit_catalog(
            args.roots,
            run_id_filter=args.run_id_filter,
            recursive=recursive,
        )
        if args.output_dir is not None:
            write_catalog_audit_artifacts(audit, args.output_dir)
        print(
            json.dumps(audit.to_dict(), indent=2)
            if args.as_json
            else generate_catalog_audit_markdown(audit)
        )
        if args.fail_on_issues and not audit.all_passed:
            return 2
        return 0

    index = build_catalog_index(args.roots, recursive=recursive)
    if args.output_dir is not None:
        write_catalog_index_artifacts(index, args.output_dir)
    print(
        json.dumps(index.to_dict(), indent=2)
        if args.as_json
        else generate_catalog_index_markdown(index)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
