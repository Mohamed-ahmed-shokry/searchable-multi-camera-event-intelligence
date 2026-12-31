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
