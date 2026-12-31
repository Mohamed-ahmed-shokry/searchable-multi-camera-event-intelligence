"""Cross-phase data collectors for executive intelligence digests."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from event_intelligence.alerts import (
    SEVERITY_RANK,
    evaluate_alert_policy,
    load_alert_policy,
)
from event_intelligence.catalog import audit_catalog, build_catalog_index
from event_intelligence.digest.types import (
    DigestAlertSummary,
    DigestCatalogSummary,
)


def summarize_catalog(roots: Sequence[str | Path]) -> DigestCatalogSummary:
    """Build an aggregated catalog index and integrity audit summary."""
    index = build_catalog_index(roots)
    audit = audit_catalog(roots)

    error_count = 0
    warning_count = 0
    for result in audit.run_results:
        for finding in result.findings:
            sev = str(finding.severity).strip().lower()
            if sev == "error":
                error_count += 1
            elif sev == "warning":
                warning_count += 1

    return DigestCatalogSummary(
        roots=tuple(str(r) for r in index.roots),
        total_runs=index.total_runs,
        healthy_runs=index.healthy_runs,
        unhealthy_runs=index.unhealthy_runs,
        total_events=index.total_events,
        total_tracks=index.total_tracks,
        total_insights=index.total_insights,
        total_transitions=index.total_transitions,
        total_journeys=index.total_journeys,
        total_clips=index.total_clips,
        audit_error_count=error_count,
        audit_warning_count=warning_count,
        runs=tuple(r.to_dict() for r in index.runs),
    )


def summarize_alerts(
    policy_path: str | Path,
    roots: Sequence[str | Path],
    *,
    min_severity: str | None = None,
    top_n: int = 10,
) -> DigestAlertSummary:
    """Evaluate a declarative alert policy and summarize triggered alerts."""
    policy = load_alert_policy(policy_path)
    report = evaluate_alert_policy(policy, roots, min_severity=min_severity)

    rule_counts = Counter(alert.rule_id for alert in report.alerts)
    ranked = sorted(
        report.alerts,
        key=lambda a: (
            -SEVERITY_RANK.get(a.severity, 0),
            -a.hit_count,
            a.alert_id,
        ),
    )
    top_alerts = tuple(
        {
            "alert_id": a.alert_id,
            "rule_id": a.rule_id,
            "rule_name": a.rule_name,
            "severity": a.severity,
            "run_id": a.run_id,
            "camera_id": a.camera_id,
            "zone_id": a.zone_id,
            "hit_count": a.hit_count,
            "summary": a.summary,
        }
        for a in ranked[: max(0, top_n)]
    )

    return DigestAlertSummary(
        policy_id=report.policy_id,
        policy_name=report.policy_name,
        total_alerts=report.total_alerts,
        severity_counts=dict(report.severity_counts),
        rule_counts=dict(sorted(rule_counts.items())),
        top_alerts=top_alerts,
    )
