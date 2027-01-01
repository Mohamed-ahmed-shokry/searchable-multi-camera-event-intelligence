"""CLI entrypoint: ``python -m event_intelligence.digest``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from event_intelligence.digest.collector import build_executive_digest
from event_intelligence.digest.report import write_digest_artifacts


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for ``event-intelligence digest``."""
    parser = argparse.ArgumentParser(
        prog="event-intelligence digest",
        description=(
            "Generate a unified executive intelligence briefing aggregating catalog, "
            "alerts, forensic case verification, and dry-run retention governance."
        ),
    )
    parser.add_argument(
        "--title",
        default="Event Intelligence Executive Digest",
        help="Briefing title shown in digest.md and digest.json.",
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        required=True,
        help="One or more root directories to index and audit in the catalog.",
    )
    parser.add_argument(
        "--alert-policy",
        default=None,
        help="Optional YAML alert policy to evaluate across --roots.",
    )
    parser.add_argument(
        "--min-severity",
        default=None,
        help="Optional minimum alert severity filter when --alert-policy is set.",
    )
    parser.add_argument(
        "--cases-root",
        default=None,
        help="Optional root directory of forensic case bundles to verify.",
    )
    parser.add_argument(
        "--retention-policy",
        default=None,
        help="Optional YAML retention policy to evaluate in safe dry-run mode.",
    )
    parser.add_argument(
        "--retention-roots",
        nargs="+",
        default=None,
        help="Optional roots for retention evaluation (defaults to --roots).",
    )
    parser.add_argument(
        "--top-alerts",
        type=int,
        default=10,
        help="Maximum number of top alerts included in the digest (default: 10).",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Optional directory to write digest.json, digest_runs.csv, digest.md, and digest.html.",
    )
    parser.add_argument(
        "--fail-on-issues",
        action="store_true",
        help="Exit with code 2 when unhealthy runs, audit errors, or failed cases exist.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the structured ExecutiveDigest JSON payload to stdout.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the executive digest CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        digest = build_executive_digest(
            args.roots,
            title=args.title,
            alert_policy=args.alert_policy,
            min_severity=args.min_severity,
            cases_root=args.cases_root,
            retention_policy=args.retention_policy,
            retention_roots=args.retention_roots,
            top_alerts=args.top_alerts,
        )
    except (FileNotFoundError, ValueError, TypeError) as exc:
        print(f"digest error: {exc}", file=sys.stderr)
        return 1

    artifacts = (
        write_digest_artifacts(digest, args.output_dir)
        if args.output_dir is not None
        else None
    )

    if args.json:
        payload = digest.to_dict()
        if artifacts is not None:
            payload["artifacts"] = {k: str(v) for k, v in artifacts.items()}
        print(json.dumps(payload, indent=2))
    else:
        cat = digest.catalog
        print(
            f"{digest.title}: {cat.total_runs} runs "
            f"({cat.healthy_runs} healthy, {cat.unhealthy_runs} unhealthy), "
            f"{cat.total_events} events, {cat.total_insights} insights, "
            f"{cat.total_journeys} journeys"
        )
        if digest.alerts is not None:
            print(f"  alerts: {digest.alerts.total_alerts} triggered")
        if digest.cases is not None:
            print(
                f"  cases: {digest.cases.verified_cases}/{digest.cases.total_cases} verified"
            )
        if digest.retention is not None:
            print(
                f"  retention: {digest.retention.total_artifacts} artifacts "
                f"({digest.retention.prunable_count} prunable, "
                f"{digest.retention.reclaimable_mb:.2f} MB reclaimable)"
            )
        if artifacts is not None:
            print(f"  wrote: {artifacts['markdown']}")
            print(f"  wrote: {artifacts['html']}")

    if args.fail_on_issues and digest.has_issues:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
