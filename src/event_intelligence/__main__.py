"""Unified top-level CLI entrypoint: ``python -m event_intelligence <subcommand>``."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version

_SUBCOMMANDS: dict[str, tuple[str, str]] = {
    "pipeline": (
        "event_intelligence.pipeline",
        "Run the end-to-end single- or multi-camera CV pipeline.",
    ),
    "search": (
        "event_intelligence.search",
        "Query SQLite intelligence.db (events, tracks, insights, journeys, bundles).",
    ),
    "multicam": (
        "event_intelligence.multicam.__main__",
        "Correlate cross-camera transitions, validate topology, or calibrate clocks.",
    ),
    "compare": (
        "event_intelligence.compare.__main__",
        "Compare pipeline runs, analyze trends, and enforce CV regression gates.",
    ),
    "evaluate": (
        "event_intelligence.evaluation.evaluate_pipeline",
        "Run quantitative MOT17 and qualitative surveillance CV evaluations.",
    ),
    "batch": (
        "event_intelligence.batch.__main__",
        "Execute declarative YAML batch sweeps with regression gating and trends.",
    ),
    "catalog": (
        "event_intelligence.catalog.__main__",
        "Index multi-run catalogs, run federated search, and audit evidence integrity.",
    ),
    "alerts": (
        "event_intelligence.alerts.__main__",
        "Evaluate declarative YAML alert policies and export incident triage reports.",
    ),
    "cases": (
        "event_intelligence.cases.__main__",
        "Package forensic alert cases with visual redaction and SHA-256 verification.",
    ),
    "retention": (
        "event_intelligence.retention.__main__",
        "Evaluate YAML retention policies, enforce legal holds, and prune old artifacts.",
    ),
    "digest": (
        "event_intelligence.digest.__main__",
        "Generate cross-phase executive briefings across catalog, alerts, cases, and retention.",
    ),
    "doctor": (
        "event_intelligence.doctor.__main__",
        "Check Python runtime, dependencies, detection extras, YAML configs, and artifact roots.",
    ),
    "replay": (
        "event_intelligence.replay.__main__",
        "Render selective annotated and privacy-redacted review videos from intelligence.db.",
    ),
}

_ALIASES: dict[str, str] = {
    "evaluation": "evaluate",
}


def _package_version() -> str:
    try:
        return version("searchable-multi-camera-event-intelligence")
    except PackageNotFoundError:
        return "0.1.0"


def format_help() -> str:
    """Format top-level CLI help listing all available subcommands."""
    lines = [
        "usage: event-intelligence <subcommand> [options]",
        "   or: python -m event_intelligence <subcommand> [options]",
        "",
        "Searchable Multi-Camera Event Intelligence unified CLI.",
        "",
        "subcommands:",
    ]
    for name, (_, desc) in _SUBCOMMANDS.items():
        lines.append(f"  {name:<10} {desc}")
    lines.extend(
        [
            "",
            "options:",
            "  -h, --help     Show this help message and exit.",
            "  -V, --version  Show package version and exit.",
            "",
            "Run 'python -m event_intelligence <subcommand> --help' for subcommand options.",
        ]
    )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch top-level CLI subcommands with backward-compatible pipeline passthrough."""
    args = list(sys.argv[1:] if argv is None else argv)

    if not args or args[0] in ("-h", "--help"):
        print(format_help())
        return 0

    if args[0] in ("-V", "--version"):
        print(f"event-intelligence {_package_version()}")
        return 0

    first = args[0]
    if first.startswith("-"):
        # Backward compatibility: `python -m event_intelligence --video ...`
        mod = importlib.import_module("event_intelligence.pipeline")
        return int(mod.main(args))

    cmd = _ALIASES.get(first, first)
    if cmd not in _SUBCOMMANDS:
        valid_list = ", ".join(_SUBCOMMANDS.keys())
        print(
            f"event-intelligence: unknown subcommand {first!r}. "
            f"Choose one of: {valid_list}.",
            file=sys.stderr,
        )
        print("Run 'python -m event_intelligence --help' for usage.", file=sys.stderr)
        return 2

    module_name, _ = _SUBCOMMANDS[cmd]
    mod = importlib.import_module(module_name)
    return int(mod.main(args[1:]))


if __name__ == "__main__":
    raise SystemExit(main())
