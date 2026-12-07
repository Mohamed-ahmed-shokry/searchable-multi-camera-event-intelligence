"""Markdown triage report rendering and structured JSON/CSV/MD artifact export."""

from __future__ import annotations

from event_intelligence.alerts.types import AlertEvaluationReport

_SEVERITY_ORDER: tuple[str, ...] = ("critical", "high", "medium", "low", "info")


def generate_alert_triage_markdown(report: AlertEvaluationReport) -> str:
    """Render a prioritized Markdown incident triage brief from an alert report."""
    counts = report.severity_counts
    lines: list[str] = [
        f"# Alert Triage Report — {report.policy_name}",
        "",
        f"- **Policy ID:** `{report.policy_id}`",
        f"- **Roots:** {', '.join(f'`{r}`' for r in report.roots)}",
        f"- **Scanned Runs:** {report.scanned_runs}",
        f"- **Total Alerts:** {report.total_alerts}",
        f"- **Highest Severity:** `{report.highest_severity or 'none'}`",
        (
            "- **Severity Breakdown:** "
            + ", ".join(f"{sev}={counts[sev]}" for sev in _SEVERITY_ORDER)
        ),
        "",
        "## Rule Evaluation Summary",
        "",
        "| Rule ID | Name | Kind | Severity | Enabled | Raw Matches | Emitted | Suppressed |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: |",
    ]

    for summary in report.rule_summaries:
        lines.append(
            f"| `{summary.rule_id}` | {summary.rule_name} | `{summary.rule_kind}` "
            f"| `{summary.severity}` | {'yes' if summary.enabled else 'no'} "
            f"| {summary.raw_matches} | {summary.emitted_alerts} | {summary.suppressed_matches} |"
        )

    lines.extend(["", "## Prioritized Alerts", ""])
    if not report.alerts:
        lines.append("_No alerts triggered by this policy._")
        return "\n".join(lines) + "\n"

    for sev in _SEVERITY_ORDER:
        sev_alerts = [a for a in report.alerts if a.severity == sev]
        if not sev_alerts:
            continue
        lines.extend([f"### {sev.upper()} ({len(sev_alerts)})", ""])
        for alert in sev_alerts:
            track_label = (
                f"track `{alert.track_id}`" if alert.track_id is not None else "n/a"
            )
            zone_label = f"`{alert.zone_id}`" if alert.zone_id else "n/a"
            cam_label = f"`{alert.camera_id}`" if alert.camera_id else "default"
            lines.append(
                f"- **{alert.alert_id}** (`{alert.rule_id}` — {alert.rule_name}) "
                f"| run `{alert.run_id}` | camera {cam_label} | zone {zone_label} "
                f"| {track_label} | `{alert.start_time:.2f}s–{alert.end_time:.2f}s` "
                f"| hits: `{alert.hit_count}`"
            )
            lines.append(f"  - {alert.summary}")
            if alert.evidence_snapshots:
                snap_links = ", ".join(
                    f"[snapshot]({p})" for p in alert.evidence_snapshots[:3]
                )
                lines.append(f"  - Evidence snapshots: {snap_links}")
            if alert.evidence_clips:
                clip_links = ", ".join(f"[clip]({p})" for p in alert.evidence_clips[:3])
                lines.append(f"  - Evidence clips: {clip_links}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
