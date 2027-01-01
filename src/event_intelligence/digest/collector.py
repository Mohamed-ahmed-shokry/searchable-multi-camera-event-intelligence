"""Cross-phase data collectors for executive intelligence digests."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from event_intelligence.alerts import (
    SEVERITY_RANK,
    evaluate_alert_policy,
    load_alert_policy,
)
from event_intelligence.cases import verify_case_package
from event_intelligence.catalog import audit_catalog, build_catalog_index
from event_intelligence.digest.types import (
    DigestAlertSummary,
    DigestCaseEntry,
    DigestCasesSummary,
    DigestCatalogSummary,
    DigestRetentionSummary,
    ExecutiveDigest,
)
from event_intelligence.retention import (
    evaluate_retention_policy,
    load_retention_policy,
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


def discover_case_dirs(cases_root: str | Path) -> list[Path]:
    """Discover forensic case directories containing ``case_manifest.json``."""
    root = Path(cases_root)
    if not root.exists():
        return []
    if (root / "case_manifest.json").is_file():
        return [root]

    discovered: list[Path] = []
    for child in sorted(root.iterdir()):
        if child.is_dir() and (child / "case_manifest.json").is_file():
            discovered.append(child)
    return discovered


def summarize_cases(cases_root: str | Path) -> DigestCasesSummary:
    """Verify every discovered forensic case package under ``cases_root``."""
    root = Path(cases_root)
    entries: list[DigestCaseEntry] = []
    for case_dir in discover_case_dirs(root):
        report = verify_case_package(case_dir)
        entries.append(
            DigestCaseEntry(
                case_id=report.case_id or case_dir.name,
                case_dir=case_dir.as_posix(),
                ok=report.is_valid,
                checked_count=report.checked_files,
                error_count=len(report.findings),
                warning_count=0,
            )
        )

    verified = sum(1 for e in entries if e.ok)
    failed = len(entries) - verified
    return DigestCasesSummary(
        cases_root=root.as_posix(),
        total_cases=len(entries),
        verified_cases=verified,
        failed_cases=failed,
        cases=tuple(entries),
    )


def summarize_retention(
    policy_path: str | Path,
    roots: Sequence[str | Path],
) -> DigestRetentionSummary:
    """Evaluate a retention policy in safe dry-run mode and summarize storage."""
    policy = load_retention_policy(policy_path)
    report = evaluate_retention_policy(policy, roots, dry_run=True, apply_delete=False)
    total_bytes = sum(d.size_bytes for d in report.decisions)
    return DigestRetentionSummary(
        policy_id=report.policy_id,
        policy_name=report.policy_name,
        total_artifacts=report.total_scanned,
        kept_count=report.kept_count,
        held_count=report.held_count,
        prunable_count=report.prune_candidate_count,
        total_bytes=total_bytes,
        reclaimable_bytes=report.reclaimable_bytes,
    )


def build_executive_digest(
    roots: Sequence[str | Path],
    *,
    title: str = "Event Intelligence Executive Digest",
    alert_policy: str | Path | None = None,
    min_severity: str | None = None,
    cases_root: str | Path | None = None,
    retention_policy: str | Path | None = None,
    retention_roots: Sequence[str | Path] | None = None,
    top_alerts: int = 10,
    generated_at: str | None = None,
) -> ExecutiveDigest:
    """Assemble a unified cross-phase executive intelligence briefing."""
    if not roots:
        raise ValueError("roots must contain at least one directory")

    timestamp = generated_at or datetime.now(UTC).isoformat(timespec="seconds")
    catalog_summary = summarize_catalog(roots)

    alert_summary: DigestAlertSummary | None = None
    if alert_policy is not None:
        alert_summary = summarize_alerts(
            alert_policy,
            roots,
            min_severity=min_severity,
            top_n=top_alerts,
        )

    cases_summary: DigestCasesSummary | None = None
    if cases_root is not None:
        cases_summary = summarize_cases(cases_root)

    retention_summary: DigestRetentionSummary | None = None
    if retention_policy is not None:
        eff_retention_roots = (
            list(retention_roots) if retention_roots is not None else list(roots)
        )
        retention_summary = summarize_retention(retention_policy, eff_retention_roots)

    return ExecutiveDigest(
        title=title.strip() or "Event Intelligence Executive Digest",
        generated_at=timestamp,
        catalog=catalog_summary,
        alerts=alert_summary,
        cases=cases_summary,
        retention=retention_summary,
    )
