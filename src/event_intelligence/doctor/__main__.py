"""CLI entrypoint: ``python -m event_intelligence.doctor``."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence

from event_intelligence.doctor.checks import run_doctor_checks
from event_intelligence.doctor.report import format_doctor_text, write_doctor_artifacts


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for ``event-intelligence doctor``."""
    parser = argparse.ArgumentParser(
        prog="event-intelligence doctor",
        description=(
            "Check Python runtime, core dependencies, optional detection extras, "
            "YAML configuration files, and artifact roots."
        ),
    )
    parser.add_argument(
        "--configs-dir",
        default="configs",
        help="Directory of YAML configs to validate (default: configs).",
    )
    parser.add_argument(
        "--skip-configs",
        action="store_true",
        help="Skip YAML configuration directory checks.",
    )
    parser.add_argument(
        "--roots",
        nargs="*",
        default=[],
        help="Optional artifact root directories to verify (e.g. outputs/runs outputs/cases).",
    )
    parser.add_argument(
        "--require-detection",
        action="store_true",
        help="Treat missing optional detection extras (torch, ultralytics, lap) as errors.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Optional directory to write doctor.json and doctor.md.",
    )
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        help="Exit with code 2 if any diagnostic check reports status 'error'.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit report as JSON to stdout instead of formatted text.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run readiness diagnostics and return process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    configs_dir = None if args.skip_configs else args.configs_dir
    report = run_doctor_checks(
        configs_dir=configs_dir,
        roots=args.roots,
        require_detection=args.require_detection,
    )

    artifacts: dict[str, str] = {}
    if args.output_dir:
        written = write_doctor_artifacts(report, args.output_dir)
        artifacts = {key: str(path) for key, path in written.items()}

    if args.as_json:
        payload = report.to_dict()
        if artifacts:
            payload["artifacts"] = artifacts
        print(json.dumps(payload, indent=2))
    else:
        print(format_doctor_text(report))
        if artifacts:
            print("")
            for key, path in artifacts.items():
                print(f"Wrote {key}: {path}")

    if args.fail_on_error and report.has_errors:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
