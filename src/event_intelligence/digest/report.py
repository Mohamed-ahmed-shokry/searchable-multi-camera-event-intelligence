"""Markdown briefing renderer and artifact exporters for executive digests."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from event_intelligence.digest.html_report import generate_digest_html
from event_intelligence.digest.types import ExecutiveDigest

DIGEST_RUNS_CSV_COLUMNS: tuple[str, ...] = (
    "run_id",
    "camera_count",
    "event_count",
    "track_count",
    "insight_count",
    "transition_count",
    "journey_count",
    "clip_count",
    "schema_ok",
    "has_analytics",
    "has_report",
)

_SEVERITY_ORDER: tuple[str, ...] = ("critical", "high", "medium", "low", "info")


def generate_digest_markdown(digest: ExecutiveDigest) -> str:
    """Render an ``ExecutiveDigest`` as a self-contained Markdown briefing."""
    status_label = "ISSUES DETECTED" if digest.has_issues else "HEALTHY"
    cat = digest.catalog
    lines = [
        f"# {digest.title}",
        "",
        f"- **Generated at:** `{digest.generated_at}`",
        f"- **Overall status:** **{status_label}**",
        f"- **Catalog roots:** {', '.join(f'`{r}`' for r in cat.roots) or '(none)'}",
        "",
        "## Executive KPIs",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total runs | {cat.total_runs} |",
        f"| Healthy runs | {cat.healthy_runs} |",
        f"| Unhealthy runs | {cat.unhealthy_runs} |",
        f"| Total tracks | {cat.total_tracks} |",
        f"| Total events | {cat.total_events} |",
        f"| Total insights | {cat.total_insights} |",
        f"| Cross-camera transitions | {cat.total_transitions} |",
        f"| Stitched journeys | {cat.total_journeys} |",
        f"| Video evidence clips | {cat.total_clips} |",
        f"| Catalog audit errors | {cat.audit_error_count} |",
        f"| Catalog audit warnings | {cat.audit_warning_count} |",
        "",
    ]

    if digest.alerts is not None:
        al = digest.alerts
        lines.extend(
            [
                "## Alert Policy Triage",
                "",
                f"- **Policy:** `{al.policy_id}` ({al.policy_name})",
                f"- **Total alerts:** {al.total_alerts}",
                "",
                "| Severity | Count |",
                "| --- | ---: |",
            ]
        )
        for sev in _SEVERITY_ORDER:
            lines.append(f"| {sev} | {al.severity_counts.get(sev, 0)} |")
        lines.append("")

        if al.total_alerts > 0:
            counts = [str(al.severity_counts.get(sev, 0)) for sev in _SEVERITY_ORDER]
            lines.extend(
                [
                    "```mermaid",
                    "xychart-beta",
                    '    title "Triggered Alerts by Severity"',
                    f"    x-axis [{', '.join(f'{chr(34)}{s}{chr(34)}' for s in _SEVERITY_ORDER)}]",
                    '    y-axis "Alerts" 0 --> '
                    + str(max(al.severity_counts.values(), default=1)),
                    f"    bar [{', '.join(counts)}]",
                    "```",
                    "",
                ]
            )

        if al.top_alerts:
            lines.extend(
                [
                    "### Top Alerts",
                    "",
                    "| Alert ID | Severity | Rule | Run | Hits | Summary |",
                    "| --- | --- | --- | --- | ---: | --- |",
                ]
            )
            for item in al.top_alerts:
                lines.append(
                    f"| `{item['alert_id']}` | `{item['severity']}` | "
                    f"`{item['rule_id']}` | `{item['run_id']}` | "
                    f"{item['hit_count']} | {item['summary']} |"
                )
            lines.append("")

    if digest.cases is not None:
        cs = digest.cases
        lines.extend(
            [
                "## Forensic Case Integrity",
                "",
                f"- **Cases root:** `{cs.cases_root}`",
                (
                    f"- **Total cases:** {cs.total_cases} "
                    f"(verified: {cs.verified_cases}, failed: {cs.failed_cases})"
                ),
                "",
            ]
        )
        if cs.cases:
            lines.extend(
                [
                    "| Case ID | Status | Checked Files | Findings |",
                    "| --- | --- | ---: | ---: |",
                ]
            )
            for entry in cs.cases:
                badge = "VERIFIED" if entry.ok else "FAILED"
                lines.append(
                    f"| `{entry.case_id}` | {badge} | {entry.checked_count} | "
                    f"{entry.error_count} |"
                )
            lines.append("")

    if digest.retention is not None:
        ret = digest.retention
        lines.extend(
            [
                "## Retention Governance (Dry-Run)",
                "",
                f"- **Policy:** `{ret.policy_id}` ({ret.policy_name})",
                (
                    f"- **Artifacts scanned:** {ret.total_artifacts} "
                    f"(keep: {ret.kept_count}, hold: {ret.held_count}, "
                    f"prunable: {ret.prunable_count})"
                ),
                (
                    f"- **Footprint:** {ret.total_mb:.2f} MB total, "
                    f"{ret.reclaimable_mb:.2f} MB reclaimable"
                ),
                "",
            ]
        )

    lines.extend(["## Catalog Runs", ""])
    if cat.runs:
        lines.extend(
            [
                "| Run ID | Cameras | Events | Tracks | Insights | Journeys | Clips | Schema |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
            ]
        )
        for run in cat.runs:
            schema_badge = "ok" if run.get("schema_ok") else "error"
            lines.append(
                f"| `{run.get('run_id', '')}` | {run.get('camera_count', 0)} | "
                f"{run.get('event_count', 0)} | {run.get('track_count', 0)} | "
                f"{run.get('insight_count', 0)} | {run.get('journey_count', 0)} | "
                f"{run.get('clip_count', 0)} | {schema_badge} |"
            )
    else:
        lines.append("_No pipeline runs discovered._")

    lines.append("")
    return "\n".join(lines)


def write_digest_artifacts(
    digest: ExecutiveDigest,
    output_dir: str | Path,
) -> dict[str, Path]:
    """Write ``digest.json``, ``digest_runs.csv``, ``digest.md``, and ``digest.html``."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "digest.json"
    json_path.write_text(
        json.dumps(digest.to_dict(), indent=2) + "\n",
        encoding="utf-8",
    )

    csv_path = out / "digest_runs.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=DIGEST_RUNS_CSV_COLUMNS)
        writer.writeheader()
        for run in digest.catalog.runs:
            row = {col: run.get(col, "") for col in DIGEST_RUNS_CSV_COLUMNS}
            writer.writerow(row)

    md_path = out / "digest.md"
    md_path.write_text(generate_digest_markdown(digest), encoding="utf-8")

    html_path = out / "digest.html"
    html_path.write_text(generate_digest_html(digest), encoding="utf-8")

    return {
        "json": json_path,
        "csv": csv_path,
        "markdown": md_path,
        "html": html_path,
    }
