"""CLI entrypoint for declarative alert policy evaluation: ``python -m event_intelligence.alerts``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from event_intelligence.alerts.engine import evaluate_alert_policy
from event_intelligence.alerts.policy import load_alert_policy
from event_intelligence.alerts.report import (
    generate_alert_triage_markdown,
    write_alert_artifacts,
)
from event_intelligence.alerts.types import SEVERITY_RANK


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for ``python -m event_intelligence.alerts``."""
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate declarative YAML alert policies across single pipeline runs "
            "or multi-run catalogs, coalesce repeated triggers, and export triage reports."
        )
    )
    parser.add_argument(
        "--policy",
        type=Path,
        required=True,
        help="Path to the YAML alert policy file (e.g. configs/alert_policy.yaml).",
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        type=Path,
        default=[Path("outputs/runs")],
        help="One or more run directories or catalog roots to evaluate (default: outputs/runs).",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Only inspect direct child run directories rather than recursing into nested trees.",
    )
    parser.add_argument(
        "--run-id",
        dest="run_id_filter",
        default=None,
        help="Case-insensitive substring filter on run_id.",
    )
    parser.add_argument(
        "--min-severity",
        choices=tuple(SEVERITY_RANK),
        default=None,
        help="Only evaluate rules at or above this severity level.",
    )
    parser.add_argument(
        "--fail-on-severity",
        choices=tuple(SEVERITY_RANK),
        default=None,
        help="Exit with code 2 if any emitted alert meets or exceeds this severity.",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate the YAML alert policy and exit without scanning runs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory to write alerts.json, alerts.csv, and alert_triage_report.md.",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit structured JSON output to stdout instead of Markdown.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the declarative alert policy evaluation CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        policy = load_alert_policy(args.policy)
    except (FileNotFoundError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.validate_only:
        payload = {
            "valid": True,
            "policy_id": policy.policy_id,
            "name": policy.name,
            "total_rules": len(policy.rules),
            "enabled_rules": len(policy.enabled_rules),
        }
        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"Policy '{policy.policy_id}' ({policy.name}) is valid: "
                f"{len(policy.enabled_rules)}/{len(policy.rules)} rules enabled."
            )
        return 0

    report = evaluate_alert_policy(
        policy,
        args.roots,
        run_id_filter=args.run_id_filter,
        min_severity=args.min_severity,
        recursive=not args.no_recursive,
    )

    if args.output_dir is not None:
        write_alert_artifacts(report, args.output_dir)

    print(
        json.dumps(report.to_dict(), indent=2)
        if args.as_json
        else generate_alert_triage_markdown(report)
    )

    if args.fail_on_severity and report.exceeds_severity(args.fail_on_severity):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
