"""Markdown forensic case dossier rendering."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from event_intelligence.alerts.types import AlertRecord
from event_intelligence.cases.types import PackagedArtifact, RedactionConfig

_SEVERITY_ORDER: tuple[str, ...] = ("critical", "high", "medium", "low", "info")


def generate_case_dossier_markdown(
    *,
    case_id: str,
    title: str,
    created_at: str,
    policy_id: str,
    policy_name: str,
    redaction: RedactionConfig,
    alerts: Sequence[AlertRecord],
    severity_counts: Mapping[str, int],
    media_artifacts: Sequence[PackagedArtifact],
) -> str:
    """Render a self-contained Markdown forensic case dossier with local media links."""
    redacted_count = sum(
        1
        for a in media_artifacts
        if a.artifact_type == "snapshot" and a.redaction_applied
    )
    lines: list[str] = [
        f"# Forensic Case Dossier — {title}",
        "",
        f"- **Case ID:** `{case_id}`",
        f"- **Created At:** `{created_at}`",
        f"- **Source Policy:** `{policy_id}` ({policy_name})",
        (
            f"- **Visual Redaction:** mode=`{redaction.mode}`, method=`{redaction.method}`"
            f" (redacted snapshots: `{redacted_count}`)"
        ),
        f"- **Included Alerts:** {len(alerts)}",
        (
            "- **Severity Breakdown:** "
            + ", ".join(
                f"{sev}={severity_counts.get(sev, 0)}" for sev in _SEVERITY_ORDER
            )
        ),
        "",
        "## Prioritized Alerts",
        "",
    ]

    artifacts_by_alert: dict[str, list[PackagedArtifact]] = {}
    for art in media_artifacts:
        if art.alert_id:
            artifacts_by_alert.setdefault(art.alert_id, []).append(art)

    if not alerts:
        lines.append("_No alerts matched the case filter criteria._")
        lines.append("")
    else:
        for sev in _SEVERITY_ORDER:
            sev_alerts = [a for a in alerts if a.severity == sev]
            if not sev_alerts:
                continue
            lines.extend([f"### {sev.upper()} ({len(sev_alerts)})", ""])
            for alert in sev_alerts:
                cam_label = f"`{alert.camera_id}`" if alert.camera_id else "default"
                zone_label = f"`{alert.zone_id}`" if alert.zone_id else "n/a"
                track_label = (
                    f"track `{alert.track_id}`" if alert.track_id is not None else "n/a"
                )
                lines.append(
                    f"- **{alert.alert_id}** (`{alert.rule_id}` — {alert.rule_name}) "
                    f"| run `{alert.run_id}` | camera {cam_label} | zone {zone_label} "
                    f"| {track_label} | `{alert.start_time:.2f}s–{alert.end_time:.2f}s` "
                    f"| hits: `{alert.hit_count}`"
                )
                lines.append(f"  - {alert.summary}")
                alert_media = artifacts_by_alert.get(alert.alert_id, [])
                if alert_media:
                    links = []
                    for item in alert_media:
                        badge = " [redacted]" if item.redaction_applied else ""
                        links.append(
                            f"[{item.artifact_type}{badge}]({item.relative_path})"
                        )
                    lines.append(f"  - Packaged media: {', '.join(links)}")
            lines.append("")

    lines.extend(
        [
            "## Chain-of-Custody Media Inventory",
            "",
            "| Path | Type | Alert | Redacted | Bytes | SHA-256 (prefix) |",
            "| --- | --- | --- | --- | ---: | --- |",
        ]
    )
    if not media_artifacts:
        lines.append("| _none_ | — | — | — | 0 | — |")
    else:
        for art in media_artifacts:
            red_label = (
                f"yes ({art.redacted_box_count} boxes)"
                if art.redaction_applied
                else "no"
            )
            lines.append(
                f"| `{art.relative_path}` | `{art.artifact_type}` | `{art.alert_id or '—'}` "
                f"| {red_label} | {art.byte_size} | `{art.sha256[:16]}...` |"
            )

    return "\n".join(lines).rstrip() + "\n"
