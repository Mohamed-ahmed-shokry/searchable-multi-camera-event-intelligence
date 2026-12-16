"""CLI entrypoint for ``event-intelligence retention`` / ``python -m event_intelligence.retention``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from event_intelligence.retention.engine import evaluate_retention_policy
from event_intelligence.retention.policy import (
    load_retention_policy,
    validate_retention_policy,
)
from event_intelligence.retention.report import write_retention_artifacts


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for retention governance and artifact pruning."""
    parser = argparse.ArgumentParser(
        prog="event-intelligence retention",
        description=(
            "Evaluate declarative YAML retention policies across managed CV runs, "
            "batches, and forensic cases (safe dry-run by default)."
        ),
    )
    parser.add_argument(
        "--policy",
        required=True,
        metavar="POLICY_YAML",
        help="Path to declarative YAML retention policy file.",
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        default=["outputs/runs", "outputs/batches", "outputs/cases"],
        help=(
            "Root directories to scan for runs, batches, and cases "
            "(default: outputs/runs outputs/batches outputs/cases)."
        ),
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate the retention policy YAML and exit without scanning artifacts.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help=(
            "Actually delete directories marked 'prune'. Without this flag, "
            "retention runs in safe dry-run mode."
        ),
    )
    parser.add_argument(
        "--fail-on-prunable",
        action="store_true",
        help="Exit with code 2 if any artifacts are marked for pruning (CI gate).",
    )
    parser.add_argument(
        "--output-dir",
        help="Write retention_audit.json, retention_decisions.csv, and retention_report.md.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON output to stdout.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the retention governance CLI."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        policy = load_retention_policy(args.policy)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Failed to load retention policy: {exc}", file=sys.stderr)
        return 2

    issues = validate_retention_policy(policy)
    if issues:
        for issue in issues:
            print(f"Policy validation error: {issue}", file=sys.stderr)
        return 2

    if args.validate_only:
        if args.as_json:
            print(
                json.dumps(
                    {
                        "valid": True,
                        "policy_id": policy.policy_id,
                        "rule_count": len(policy.rules),
                    },
                    indent=2,
                )
            )
        else:
            print(
                f"Retention policy '{policy.policy_id}' is valid "
                f"({len(policy.rules)} rules)."
            )
        return 0

    report = evaluate_retention_policy(
        policy,
        args.roots,
        dry_run=not args.apply,
        apply_delete=bool(args.apply),
    )

    if args.output_dir:
        write_retention_artifacts(report, args.output_dir)

    if args.as_json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        mode = "APPLY" if args.apply else "DRY-RUN"
        print(
            f"Retention [{mode}] policy={report.policy_id} scanned={report.total_scanned} "
            f"keep={report.kept_count} hold={report.held_count} "
            f"prune={report.prune_candidate_count} deleted={report.deleted_count} "
            f"reclaimable={report.reclaimable_bytes / (1024.0 * 1024.0):.2f}MB"
        )

    if args.fail_on_prunable and report.prune_candidate_count > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
