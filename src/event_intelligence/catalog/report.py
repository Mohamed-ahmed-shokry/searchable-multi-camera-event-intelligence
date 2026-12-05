"""Markdown report generators and JSON/CSV/Markdown artifact writers for catalog."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from event_intelligence.catalog.types import CatalogIndex


def generate_catalog_index_markdown(index: CatalogIndex) -> str:
    """Render a human-readable Markdown summary of a ``CatalogIndex``."""
    lines = [
        "# Multi-Run Intelligence Catalog",
        "",
        f"- **Roots:** {', '.join(f'`{r}`' for r in index.roots) or '(none)'}",
        (
            f"- **Runs:** {index.total_runs} total "
            f"({index.healthy_runs} healthy, {index.unhealthy_runs} unhealthy)"
        ),
        (
            f"- **Totals:** {index.total_events} events · {index.total_tracks} tracks · "
            f"{index.total_insights} insights · {index.total_transitions} transitions · "
            f"{index.total_journeys} journeys · {index.total_clips} clips"
        ),
        "",
    ]

    if not index.runs:
        lines.append("_No pipeline runs containing `intelligence.db` were discovered._")
        return "\n".join(lines) + "\n"

    lines.extend(
        [
            "| Run ID | Status | Cameras | Events | Tracks | Insights | Journeys | Clips | Artifacts |",
            "|--------|--------|---------|--------|--------|----------|----------|-------|-----------|",
        ]
    )
    for run in index.runs:
        status = "OK" if run.schema_ok else f"ERROR: {run.error or 'invalid db'}"
        cams = ", ".join(run.camera_ids) if run.camera_ids else "-"
        artifacts = []
        if run.has_config:
            artifacts.append("cfg")
        if run.has_analytics:
            artifacts.append("analytics")
        if run.has_report:
            artifacts.append("report")
        art_str = ", ".join(artifacts) if artifacts else "-"
        lines.append(
            f"| `{run.run_id}` | {status} | {cams} | {run.event_count} | "
            f"{run.track_count} | {run.insight_count} | {run.journey_count} | "
            f"{run.clip_count} | {art_str} |"
        )
    return "\n".join(lines) + "\n"


def write_catalog_index_artifacts(
    index: CatalogIndex,
    output_dir: str | Path,
) -> dict[str, Path]:
    """Write ``catalog_index.json``, ``catalog_runs.csv``, and ``catalog_report.md``."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "catalog_index.json"
    json_path.write_text(json.dumps(index.to_dict(), indent=2), encoding="utf-8")

    csv_path = out / "catalog_runs.csv"
    fieldnames = [
        "run_id",
        "run_dir",
        "schema_ok",
        "camera_count",
        "camera_ids",
        "event_count",
        "track_count",
        "insight_count",
        "transition_count",
        "journey_count",
        "clip_count",
        "has_config",
        "has_analytics",
        "has_report",
        "error",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for run in index.runs:
            writer.writerow(
                {
                    "run_id": run.run_id,
                    "run_dir": run.run_dir,
                    "schema_ok": run.schema_ok,
                    "camera_count": run.camera_count,
                    "camera_ids": ";".join(run.camera_ids),
                    "event_count": run.event_count,
                    "track_count": run.track_count,
                    "insight_count": run.insight_count,
                    "transition_count": run.transition_count,
                    "journey_count": run.journey_count,
                    "clip_count": run.clip_count,
                    "has_config": run.has_config,
                    "has_analytics": run.has_analytics,
                    "has_report": run.has_report,
                    "error": run.error or "",
                }
            )

    md_path = out / "catalog_report.md"
    md_path.write_text(generate_catalog_index_markdown(index), encoding="utf-8")

    return {
        "json": json_path,
        "csv": csv_path,
        "markdown": md_path,
    }
