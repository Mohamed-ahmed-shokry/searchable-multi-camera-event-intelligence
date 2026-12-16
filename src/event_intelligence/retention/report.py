"""Markdown retention audit report rendering and JSON/CSV/MD artifact export."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from event_intelligence.retention.types import RetentionReport

_BYTES_PER_MB = 1024.0 * 1024.0

RETENTION_CSV_COLUMNS: tuple[str, ...] = (
    "artifact_id",
    "kind",
    "decision",
    "reasons",
    "age_days",
    "size_bytes",
    "deleted",
    "error",
    "path",
)


def _format_mb(num_bytes: int) -> str:
    return f"{num_bytes / _BYTES_PER_MB:.2f} MB"


def generate_retention_markdown(report: RetentionReport) -> str:
    """Render a human-readable Markdown retention audit and pruning report."""
    mode_label = (
        "DRY-RUN (no files deleted)" if report.dry_run else "APPLY (deletions enabled)"
    )
    lines: list[str] = [
        f"# Retention Governance Audit — {report.policy_name}",
        "",
        f"- **Policy ID:** `{report.policy_id}`",
        f"- **Mode:** `{mode_label}`",
        f"- **Evaluated At:** `{report.evaluated_at}`",
        f"- **Roots:** {', '.join(f'`{r}`' for r in report.roots)}",
        f"- **Total Scanned:** {report.total_scanned}",
        (
            f"- **Decisions:** keep={report.kept_count}, hold={report.held_count}, "
            f"prune={report.prune_candidate_count}, deleted={report.deleted_count}"
        ),
        (
            f"- **Storage Impact:** reclaimable={_format_mb(report.reclaimable_bytes)}, "
            f"reclaimed={_format_mb(report.reclaimed_bytes)}"
        ),
        "",
        "## Artifact Decisions",
        "",
        "| Kind | Artifact ID | Decision | Age (days) | Size | Deleted | Reasons |",
        "| --- | --- | --- | ---: | ---: | --- | --- |",
    ]

    if not report.decisions:
        lines.append("| — | _none_ | — | 0.00 | 0.00 MB | no | — |")
    else:
        for dec in report.decisions:
            reasons_str = ", ".join(dec.reasons) if dec.reasons else "—"
            del_str = "yes" if dec.deleted else ("error" if dec.error else "no")
            lines.append(
                f"| `{dec.kind}` | `{dec.artifact_id}` | `{dec.decision}` "
                f"| {dec.age_days:.2f} | {_format_mb(dec.size_bytes)} "
                f"| {del_str} | {reasons_str} |"
            )

    return "\n".join(lines).rstrip() + "\n"


def write_retention_artifacts(
    report: RetentionReport,
    output_dir: str | Path,
) -> dict[str, Path]:
    """Write ``retention_audit.json``, ``retention_decisions.csv``, and ``retention_report.md``."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "retention_audit.json"
    csv_path = out_dir / "retention_decisions.csv"
    md_path = out_dir / "retention_report.md"

    json_path.write_text(
        json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8"
    )

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(RETENTION_CSV_COLUMNS))
        writer.writeheader()
        for dec in report.decisions:
            writer.writerow(
                {
                    "artifact_id": dec.artifact_id,
                    "kind": dec.kind,
                    "decision": dec.decision,
                    "reasons": ";".join(dec.reasons),
                    "age_days": f"{dec.age_days:.4f}",
                    "size_bytes": str(dec.size_bytes),
                    "deleted": "true" if dec.deleted else "false",
                    "error": dec.error,
                    "path": dec.path,
                }
            )

    md_path.write_text(generate_retention_markdown(report), encoding="utf-8")
    return {
        "json": json_path,
        "csv": csv_path,
        "markdown": md_path,
    }
