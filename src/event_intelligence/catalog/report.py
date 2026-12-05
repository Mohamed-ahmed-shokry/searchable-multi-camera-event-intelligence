"""Markdown report generators and JSON/CSV/Markdown artifact writers for catalog."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from event_intelligence.catalog.types import (
    CatalogIndex,
    FederatedSearchReport,
)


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


def generate_federated_search_markdown(report: FederatedSearchReport) -> str:
    """Render a human-readable Markdown summary of a ``FederatedSearchReport``."""
    filter_pairs = ", ".join(f"`{k}={v}`" for k, v in sorted(report.filters.items()))
    lines = [
        f"# Federated Search Report ({report.query_kind})",
        "",
        f"- **Roots:** {', '.join(f'`{r}`' for r in report.roots) or '(none)'}",
        (
            f"- **Coverage:** {report.matched_runs}/{report.scanned_runs} runs matched · "
            f"{report.total_hits} hits"
        ),
        f"- **Filters:** {filter_pairs or '(none)'}",
        "",
    ]

    if report.total_hits == 0:
        lines.append("_No matching records found across discovered runs._")
        return "\n".join(lines) + "\n"

    if report.query_kind == "events":
        lines.extend(
            [
                "| Run ID | Event ID | Type | Camera | Track | Zone | Window (s) | Duration (s) | Clip |",
                "|--------|----------|------|--------|-------|------|------------|--------------|------|",
            ]
        )
        for hit in report.events:
            cam = hit.camera_id or "-"
            has_clip = "yes" if hit.video_clip_path else "-"
            lines.append(
                f"| `{hit.run_id}` | `{hit.event_id}` | `{hit.event_type}` | {cam} | "
                f"{hit.track_id} | `{hit.zone_id}` | "
                f"{hit.start_time:.2f}–{hit.end_time:.2f} | "
                f"{hit.duration_seconds:.2f} | {has_clip} |"
            )
    elif report.query_kind == "insights":
        lines.extend(
            [
                "| Run ID | Insight ID | Type | Severity | Camera | Zone | Window (s) | Description |",
                "|--------|------------|------|----------|--------|------|------------|-------------|",
            ]
        )
        for hit in report.insights:
            cam = hit.camera_id or "-"
            zone = f"`{hit.zone_id}`" if hit.zone_id else "-"
            desc = hit.description.replace("|", "/")
            lines.append(
                f"| `{hit.run_id}` | `{hit.insight_id}` | `{hit.insight_type}` | "
                f"**{hit.severity}** | {cam} | {zone} | "
                f"{hit.start_time:.2f}–{hit.end_time:.2f} | {desc} |"
            )
    elif report.query_kind == "journeys":
        lines.extend(
            [
                "| Run ID | Journey ID | Hops | Cameras | Window (s) | Span (s) | Mean Conf |",
                "|--------|------------|------|---------|------------|----------|-----------|",
            ]
        )
        for hit in report.journeys:
            cams = " -> ".join(hit.cameras) if hit.cameras else "-"
            lines.append(
                f"| `{hit.run_id}` | `{hit.journey_id}` | {hit.hop_count} | "
                f"{cams} | {hit.start_time:.2f}–{hit.end_time:.2f} | "
                f"{hit.total_duration_seconds:.2f} | {hit.mean_confidence:.3f} |"
            )

    return "\n".join(lines) + "\n"
