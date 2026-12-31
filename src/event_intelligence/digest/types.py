"""Domain types for cross-phase executive intelligence digests."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class DigestCatalogSummary:
    """Aggregated catalog index and evidence integrity audit snapshot."""

    roots: tuple[str, ...] = ()
    total_runs: int = 0
    healthy_runs: int = 0
    unhealthy_runs: int = 0
    total_events: int = 0
    total_tracks: int = 0
    total_insights: int = 0
    total_transitions: int = 0
    total_journeys: int = 0
    total_clips: int = 0
    audit_error_count: int = 0
    audit_warning_count: int = 0
    runs: tuple[dict[str, Any], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize catalog summary to a JSON-compatible dictionary."""
        return {
            "roots": list(self.roots),
            "total_runs": self.total_runs,
            "healthy_runs": self.healthy_runs,
            "unhealthy_runs": self.unhealthy_runs,
            "total_events": self.total_events,
            "total_tracks": self.total_tracks,
            "total_insights": self.total_insights,
            "total_transitions": self.total_transitions,
            "total_journeys": self.total_journeys,
            "total_clips": self.total_clips,
            "audit_error_count": self.audit_error_count,
            "audit_warning_count": self.audit_warning_count,
            "runs": [dict(r) for r in self.runs],
        }


@dataclass(frozen=True, slots=True)
class DigestAlertSummary:
    """Aggregated alert policy evaluation snapshot for executive reporting."""

    policy_id: str
    policy_name: str
    total_alerts: int = 0
    severity_counts: dict[str, int] = field(default_factory=dict)
    rule_counts: dict[str, int] = field(default_factory=dict)
    top_alerts: tuple[dict[str, Any], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize alert summary to a JSON-compatible dictionary."""
        return {
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "total_alerts": self.total_alerts,
            "severity_counts": dict(self.severity_counts),
            "rule_counts": dict(self.rule_counts),
            "top_alerts": [dict(a) for a in self.top_alerts],
        }


@dataclass(frozen=True, slots=True)
class DigestCaseEntry:
    """Verification summary for a single forensic case package."""

    case_id: str
    case_dir: str
    ok: bool
    checked_count: int = 0
    error_count: int = 0
    warning_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize forensic case entry to a JSON-compatible dictionary."""
        return {
            "case_id": self.case_id,
            "case_dir": self.case_dir,
            "ok": self.ok,
            "checked_count": self.checked_count,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
        }


@dataclass(frozen=True, slots=True)
class DigestCasesSummary:
    """Aggregated forensic case integrity verification status."""

    cases_root: str
    total_cases: int = 0
    verified_cases: int = 0
    failed_cases: int = 0
    cases: tuple[DigestCaseEntry, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize forensic cases summary to a JSON-compatible dictionary."""
        return {
            "cases_root": self.cases_root,
            "total_cases": self.total_cases,
            "verified_cases": self.verified_cases,
            "failed_cases": self.failed_cases,
            "cases": [c.to_dict() for c in self.cases],
        }


@dataclass(frozen=True, slots=True)
class DigestRetentionSummary:
    """Aggregated dry-run retention governance summary."""

    policy_id: str
    policy_name: str
    total_artifacts: int = 0
    kept_count: int = 0
    held_count: int = 0
    prunable_count: int = 0
    total_bytes: int = 0
    reclaimable_bytes: int = 0

    @property
    def total_mb(self) -> float:
        return round(self.total_bytes / (1024 * 1024), 2)

    @property
    def reclaimable_mb(self) -> float:
        return round(self.reclaimable_bytes / (1024 * 1024), 2)

    def to_dict(self) -> dict[str, Any]:
        """Serialize retention summary to a JSON-compatible dictionary."""
        return {
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "total_artifacts": self.total_artifacts,
            "kept_count": self.kept_count,
            "held_count": self.held_count,
            "prunable_count": self.prunable_count,
            "total_bytes": self.total_bytes,
            "reclaimable_bytes": self.reclaimable_bytes,
            "total_mb": self.total_mb,
            "reclaimable_mb": self.reclaimable_mb,
        }


@dataclass(frozen=True, slots=True)
class ExecutiveDigest:
    """Unified cross-phase executive intelligence briefing."""

    title: str
    generated_at: str
    catalog: DigestCatalogSummary
    alerts: DigestAlertSummary | None = None
    cases: DigestCasesSummary | None = None
    retention: DigestRetentionSummary | None = None

    @property
    def has_issues(self) -> bool:
        """Return True if any catalog audit errors, unhealthy runs, or failed cases exist."""
        if self.catalog.unhealthy_runs > 0 or self.catalog.audit_error_count > 0:
            return True
        return self.cases is not None and self.cases.failed_cases > 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize executive digest to a JSON-compatible dictionary."""
        return {
            "title": self.title,
            "generated_at": self.generated_at,
            "has_issues": self.has_issues,
            "catalog": self.catalog.to_dict(),
            "alerts": self.alerts.to_dict() if self.alerts is not None else None,
            "cases": self.cases.to_dict() if self.cases is not None else None,
            "retention": (
                self.retention.to_dict() if self.retention is not None else None
            ),
        }
