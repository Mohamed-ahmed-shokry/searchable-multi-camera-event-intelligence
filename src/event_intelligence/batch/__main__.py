"""CLI entrypoint for manifest-driven batch sweeps: ``python -m event_intelligence.batch``."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from event_intelligence.batch.engine import load_batch_manifest, run_batch_manifest
from event_intelligence.batch.report import generate_batch_markdown


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for python -m event_intelligence.batch."""
    parser = argparse.ArgumentParser(
        description=(
            "Execute a declarative YAML batch manifest of single- and multi-camera "
            "CV pipeline jobs with optional regression gating and multi-run trend aggregation."
        )
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        required=True,
        help="Path to batch_manifest.yaml defining jobs, policy, and trend settings.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="Optional override for the batch output directory.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate manifest and verify video source paths without executing pipelines.",
    )
    parser.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Exit with code 2 when any job fails its baseline regression gate.",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit structured BatchRunReport JSON to stdout instead of Markdown.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the manifest-driven batch orchestration CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    manifest = load_batch_manifest(args.manifest)
    report = run_batch_manifest(
        manifest,
        output_root=args.output_root,
        dry_run=args.dry_run,
    )

    if args.as_json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(generate_batch_markdown(report))

    if report.failed_count > 0:
        return 1
    if report.regressed_count > 0 and (
        args.fail_on_regression or manifest.fail_on_regression
    ):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
