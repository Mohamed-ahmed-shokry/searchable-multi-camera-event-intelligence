"""Markdown executive reporting and JSON/CSV artifact writers for batch orchestration."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from event_intelligence.batch.types import BatchRunReport


def generate_batch_markdown(report: BatchRunReport) -> str:
    """Render a GitHub Flavored Markdown summary report for a batch run."""
    status_badge = "PASS" if report.all_passed else "ATTENTION"
    lines: list[str] = [
        f"# Batch Orchestration Report — `{report.manifest_name}`",
        "",
        f"- **Overall Status:** **`{status_badge}`**",
        f"- **Batch Directory:** `{report.batch_dir}`",
        (
            f"- **Total Jobs:** `{report.total_jobs}` "
            f"(`succeeded: {report.succeeded_count}`, `regressed: {report.regressed_count}`, "
            f"`failed: {report.failed_count}`, `skipped: {report.skipped_count}`)"
        ),
        f"- **Total Elapsed Time:** `{report.elapsed_seconds:.2f}s`",
    ]
    if report.trends_report_path:
        lines.append(f"- **Multi-Run Trends Report:** `{report.trends_report_path}`")
    lines.extend(
        [
            "",
            "## Job Outcomes",
            "",
            "| Run ID | Mode | Status | Tracks | Events | Insights | CC Transitions | Gate | Elapsed (s) | Notes |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",
        ]
    )
    for out in report.outcomes:
        gate_str = (
            "PASS"
            if out.regression_passed is True
            else ("FAIL" if out.regression_passed is False else "—")
        )
        note = out.error.replace("|", "/") if out.error else "—"
        lines.append(
            f"| `{out.run_id}` | `{out.mode}` | **`{out.status}`** | "
            f"{out.tracks_count} | {out.events_count} | {out.insights_count} | "
            f"{out.cross_camera_transitions_count} | `{gate_str}` | "
            f"{out.elapsed_seconds:.2f} | {note} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_batch_artifacts(
    report: BatchRunReport,
    output_dir: Path | str,
) -> dict[str, Path]:
    """Write batch_report.json, batch_report.md, and batch_outcomes.csv."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "batch_report.json"
    json_path.write_text(
        json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8"
    )

    md_path = out / "batch_report.md"
    md_path.write_text(generate_batch_markdown(report).strip() + "\n", encoding="utf-8")

    csv_path = out / "batch_outcomes.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "run_id",
                "status",
                "mode",
                "run_dir",
                "db_path",
                "elapsed_seconds",
                "tracks_count",
                "events_count",
                "insights_count",
                "cross_camera_transitions_count",
                "regression_passed",
                "error",
            ],
        )
        writer.writeheader()
        for item in report.outcomes:
            writer.writerow(item.to_dict())

    return {
        "json": json_path,
        "markdown": md_path,
        "outcomes_csv": csv_path,
    }
