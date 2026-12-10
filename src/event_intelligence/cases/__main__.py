"""CLI entrypoint for ``event-intelligence cases`` / ``python -m event_intelligence.cases``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from event_intelligence.alerts.engine import evaluate_alert_policy
from event_intelligence.alerts.policy import load_alert_policy, validate_alert_policy
from event_intelligence.alerts.types import SEVERITY_RANK
from event_intelligence.cases.packager import (
    build_case_package,
    load_alert_report_from_json,
)
from event_intelligence.cases.types import (
    VALID_REDACTION_METHODS,
    VALID_REDACTION_MODES,
    RedactionConfig,
)
from event_intelligence.cases.verify import verify_case_package


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for forensic case packaging and verification."""
    parser = argparse.ArgumentParser(
        prog="event-intelligence cases",
        description=(
            "Build self-contained forensic alert case packages with optional OpenCV "
            "visual privacy redaction and SHA-256 chain-of-custody verification."
        ),
    )
    parser.add_argument(
        "--verify",
        metavar="CASE_DIR",
        help="Verify SHA-256 chain-of-custody integrity of an existing case directory.",
    )
    parser.add_argument(
        "--from-alerts",
        metavar="ALERTS_JSON",
        help="Build a case package from an existing alerts.json file.",
    )
    parser.add_argument(
        "--policy",
        metavar="POLICY_YAML",
        help="Evaluate a YAML alert policy before packaging matching alerts.",
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        default=["outputs/runs"],
        help="Root directories to scan when using --policy (default: outputs/runs).",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Scan only immediate children of --roots when using --policy.",
    )
    parser.add_argument(
        "--run-id",
        dest="run_ids",
        action="append",
        help="Restrict --policy evaluation to specific run ID(s) (repeatable).",
    )
    parser.add_argument(
        "--min-severity",
        choices=sorted(SEVERITY_RANK, key=lambda s: SEVERITY_RANK[s]),
        help="Minimum alert severity to include in the packaged case.",
    )
    parser.add_argument(
        "--case-id",
        help="Explicit case identifier (defaults to --output-dir basename).",
    )
    parser.add_argument(
        "--title",
        help="Human-readable case title for case_dossier.md and case_manifest.json.",
    )
    parser.add_argument(
        "--redact",
        default="none",
        choices=sorted(VALID_REDACTION_MODES),
        help="Visual privacy redaction mode for packaged snapshots (default: none).",
    )
    parser.add_argument(
        "--redact-method",
        default="blur",
        choices=sorted(VALID_REDACTION_METHODS),
        help="Visual redaction method when --redact != none (default: blur).",
    )
    parser.add_argument(
        "--kernel-size",
        type=int,
        default=31,
        help="Odd Gaussian blur kernel size for --redact-method blur (default: 31).",
    )
    parser.add_argument(
        "--pixel-block-size",
        type=int,
        default=12,
        help="Block size in pixels for --redact-method pixelate (default: 12).",
    )
    parser.add_argument(
        "--padding-px",
        type=int,
        default=4,
        help="Bounding-box padding in pixels around redacted subjects (default: 4).",
    )
    parser.add_argument(
        "--output-dir",
        help="Destination directory for the packaged forensic case bundle.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON output to stdout.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the forensic case packager or verifier CLI."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.verify:
        result = verify_case_package(args.verify)
        if args.as_json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            status = "PASS" if result.is_valid else "FAIL"
            print(
                f"Case Verification [{status}] case_id={result.case_id or 'unknown'} "
                f"checked={result.checked_files} passed={result.passed_files} "
                f"findings={len(result.findings)}"
            )
            for finding in result.findings:
                print(
                    f"  - [{finding.code}] {finding.relative_path}: {finding.message}"
                )
        return 0 if result.is_valid else 2

    if not args.from_alerts and not args.policy:
        parser.error(
            "Provide --verify <case_dir>, --from-alerts <json>, or --policy <yaml>."
        )
    if args.from_alerts and args.policy:
        parser.error("Use either --from-alerts or --policy, not both.")
    if not args.output_dir:
        parser.error("--output-dir is required when building a case package.")

    try:
        redaction = RedactionConfig(
            mode=args.redact,
            method=args.redact_method,
            kernel_size=args.kernel_size,
            pixel_block_size=args.pixel_block_size,
            padding_px=args.padding_px,
        )
    except ValueError as exc:
        print(f"Invalid redaction configuration: {exc}", file=sys.stderr)
        return 2

    if args.from_alerts:
        try:
            report = load_alert_report_from_json(args.from_alerts)
        except (OSError, ValueError, TypeError) as exc:
            print(f"Failed to load alerts JSON: {exc}", file=sys.stderr)
            return 2
    else:
        try:
            policy = load_alert_policy(args.policy)
        except (OSError, ValueError, TypeError) as exc:
            print(f"Failed to load alert policy: {exc}", file=sys.stderr)
            return 2
        issues = validate_alert_policy(policy)
        if issues:
            for issue in issues:
                print(f"Policy validation error: {issue}", file=sys.stderr)
            return 2
        report = evaluate_alert_policy(
            policy,
            args.roots,
            recursive=not args.no_recursive,
            run_ids=args.run_ids,
            min_severity=args.min_severity,
        )

    manifest = build_case_package(
        report,
        Path(args.output_dir),
        case_id=args.case_id,
        title=args.title,
        min_severity=args.min_severity,
        redaction=redaction,
    )

    if args.as_json:
        print(json.dumps(manifest.to_dict(), indent=2))
    else:
        print(
            f"Packaged case '{manifest.case_id}' -> {Path(args.output_dir).as_posix()} "
            f"(alerts={manifest.alert_count}, artifacts={len(manifest.artifacts)}, "
            f"redacted_snapshots={manifest.redacted_snapshot_count})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
