"""Domain types for declarative alert policy evaluation and incident triage."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

SEVERITY_RANK: dict[str, int] = {
    "info": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}
VALID_ALERT_SEVERITIES: frozenset[str] = frozenset(SEVERITY_RANK)
VALID_RULE_KINDS: frozenset[str] = frozenset(
    {"event", "insight", "journey", "zone_occupancy"}
)


def normalize_severity(value: str) -> str:
    """Validate and normalize a severity label to lowercase."""
    cleaned = str(value).strip().lower()
    if cleaned not in SEVERITY_RANK:
        raise ValueError(
            f"severity must be one of {sorted(SEVERITY_RANK)}, got {value!r}"
        )
    return cleaned


@dataclass(frozen=True, slots=True)
class AlertRule:
    """Declarative rule matching events, insights, journeys, or zone occupancy."""

    rule_id: str
    name: str
    kind: str
    severity: str
    description: str = ""
    enabled: bool = True
    cooldown_seconds: float = 0.0
    min_count: int = 1
    event_type: str | None = None
    insight_type: str | None = None
    min_insight_severity: str | None = None
    zone_id: str | None = None
    camera_id: str | None = None
    min_duration: float | None = None
    min_hops: int | None = None
    min_confidence: float | None = None
    min_peak_occupancy: int | None = None
    min_total_dwell_seconds: float | None = None
    run_id_filter: str | None = None

    def __post_init__(self) -> None:
        if not self.rule_id.strip():
            raise ValueError("rule_id must be non-empty")
        if not self.name.strip():
            raise ValueError("name must be non-empty")
        if self.kind not in VALID_RULE_KINDS:
            raise ValueError(
                f"kind must be one of {sorted(VALID_RULE_KINDS)}, got {self.kind!r}"
            )
        normalize_severity(self.severity)
        if self.min_insight_severity is not None:
            normalize_severity(self.min_insight_severity)
        if self.cooldown_seconds < 0.0:
            raise ValueError("cooldown_seconds must be >= 0.0")
        if self.min_count < 1:
            raise ValueError("min_count must be >= 1")
        if self.min_duration is not None and self.min_duration < 0.0:
            raise ValueError("min_duration must be >= 0.0")
        if self.min_hops is not None and self.min_hops < 1:
            raise ValueError("min_hops must be >= 1")
        if self.min_confidence is not None and not (0.0 <= self.min_confidence <= 1.0):
            raise ValueError("min_confidence must be in [0.0, 1.0]")
        if self.min_peak_occupancy is not None and self.min_peak_occupancy < 1:
            raise ValueError("min_peak_occupancy must be >= 1")
        if (
            self.min_total_dwell_seconds is not None
            and self.min_total_dwell_seconds < 0.0
        ):
            raise ValueError("min_total_dwell_seconds must be >= 0.0")

    def to_dict(self) -> dict[str, Any]:
        """Serialize rule to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AlertRule:
        """Instantiate an AlertRule from a parsed YAML/JSON mapping."""
        if not isinstance(data, Mapping):
            raise TypeError("Each alert rule must be a mapping")
        return cls(
            rule_id=str(data.get("rule_id", "")).strip(),
            name=str(data.get("name", "")).strip(),
            kind=str(data.get("kind", "")).strip().lower(),
            severity=normalize_severity(str(data.get("severity", "medium"))),
            description=str(data.get("description", "")).strip(),
            enabled=bool(data.get("enabled", True)),
            cooldown_seconds=float(data.get("cooldown_seconds", 0.0)),
            min_count=int(data.get("min_count", 1)),
            event_type=(
                str(data["event_type"]).strip()
                if data.get("event_type") is not None
                else None
            ),
            insight_type=(
                str(data["insight_type"]).strip()
                if data.get("insight_type") is not None
                else None
            ),
            min_insight_severity=(
                normalize_severity(str(data["min_insight_severity"]))
                if data.get("min_insight_severity") is not None
                else None
            ),
            zone_id=(
                str(data["zone_id"]).strip()
                if data.get("zone_id") is not None
                else None
            ),
            camera_id=(
                str(data["camera_id"]).strip()
                if data.get("camera_id") is not None
                else None
            ),
            min_duration=(
                float(data["min_duration"])
                if data.get("min_duration") is not None
                else None
            ),
            min_hops=(
                int(data["min_hops"]) if data.get("min_hops") is not None else None
            ),
            min_confidence=(
                float(data["min_confidence"])
                if data.get("min_confidence") is not None
                else None
            ),
            min_peak_occupancy=(
                int(data["min_peak_occupancy"])
                if data.get("min_peak_occupancy") is not None
                else None
            ),
            min_total_dwell_seconds=(
                float(data["min_total_dwell_seconds"])
                if data.get("min_total_dwell_seconds") is not None
                else None
            ),
            run_id_filter=(
                str(data["run_id_filter"]).strip()
                if data.get("run_id_filter") is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class AlertPolicy:
    """Declarative collection of surveillance alert rules."""

    policy_id: str
    name: str
    description: str = ""
    rules: tuple[AlertRule, ...] = ()

    def __post_init__(self) -> None:
        if not self.policy_id.strip():
            raise ValueError("policy_id must be non-empty")
        if not self.name.strip():
            raise ValueError("name must be non-empty")

    @property
    def enabled_rules(self) -> tuple[AlertRule, ...]:
        """Return only enabled rules in policy order."""
        return tuple(rule for rule in self.rules if rule.enabled)

    def to_dict(self) -> dict[str, Any]:
        """Serialize policy to a JSON-compatible dictionary."""
        return {
            "policy_id": self.policy_id,
            "name": self.name,
            "description": self.description,
            "rules": [rule.to_dict() for rule in self.rules],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AlertPolicy:
        """Instantiate an AlertPolicy from a parsed YAML/JSON mapping."""
        if not isinstance(data, Mapping):
            raise TypeError("Alert policy document must be a mapping")
        raw_rules = data.get("rules", [])
        if not isinstance(raw_rules, list):
            raise TypeError("'rules' must be a list of rule mappings")
        return cls(
            policy_id=str(data.get("policy_id", "")).strip(),
            name=str(data.get("name", "")).strip(),
            description=str(data.get("description", "")).strip(),
            rules=tuple(AlertRule.from_dict(item) for item in raw_rules),
        )


@dataclass(frozen=True, slots=True)
class AlertRecord:
    """Single prioritized, cooldown-coalesced alert emitted by a policy rule."""

    alert_id: str
    rule_id: str
    rule_name: str
    rule_kind: str
    severity: str
    run_id: str
    run_dir: str
    camera_id: str
    zone_id: str
    track_id: int | None
    start_time: float
    end_time: float
    hit_count: int
    summary: str
    source_ids: tuple[str, ...] = ()
    evidence_snapshots: tuple[str, ...] = ()
    evidence_clips: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize alert record to a JSON-compatible dictionary."""
        return {
            "alert_id": self.alert_id,
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "rule_kind": self.rule_kind,
            "severity": self.severity,
            "run_id": self.run_id,
            "run_dir": self.run_dir,
            "camera_id": self.camera_id,
            "zone_id": self.zone_id,
            "track_id": self.track_id,
            "start_time": round(self.start_time, 4),
            "end_time": round(self.end_time, 4),
            "hit_count": self.hit_count,
            "summary": self.summary,
            "source_ids": list(self.source_ids),
            "evidence_snapshots": list(self.evidence_snapshots),
            "evidence_clips": list(self.evidence_clips),
        }


@dataclass(frozen=True, slots=True)
class RuleEvaluationSummary:
    """Execution statistics for one rule across an alert evaluation pass."""

    rule_id: str
    rule_name: str
    rule_kind: str
    severity: str
    enabled: bool
    raw_matches: int
    emitted_alerts: int
    suppressed_matches: int

    def to_dict(self) -> dict[str, Any]:
        """Serialize rule summary to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class AlertEvaluationReport:
    """Complete result of evaluating an AlertPolicy against one or more runs."""

    policy_id: str
    policy_name: str
    roots: tuple[str, ...]
    scanned_runs: int
    alerts: tuple[AlertRecord, ...] = ()
    rule_summaries: tuple[RuleEvaluationSummary, ...] = ()

    @property
    def total_alerts(self) -> int:
        """Total number of emitted alerts."""
        return len(self.alerts)

    @property
    def severity_counts(self) -> dict[str, int]:
        """Count of emitted alerts per severity level."""
        counts = dict.fromkeys(SEVERITY_RANK, 0)
        for alert in self.alerts:
            if alert.severity in counts:
                counts[alert.severity] += 1
        return counts

    @property
    def highest_severity(self) -> str | None:
        """Highest severity among emitted alerts, or None if no alerts fired."""
        if not self.alerts:
            return None
        return max(self.alerts, key=lambda a: SEVERITY_RANK[a.severity]).severity

    def exceeds_severity(self, threshold: str) -> bool:
        """Return True if any emitted alert meets or exceeds ``threshold``."""
        min_rank = SEVERITY_RANK[normalize_severity(threshold)]
        return any(SEVERITY_RANK[a.severity] >= min_rank for a in self.alerts)

    def to_dict(self) -> dict[str, Any]:
        """Serialize evaluation report to a JSON-compatible dictionary."""
        return {
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "roots": list(self.roots),
            "scanned_runs": self.scanned_runs,
            "total_alerts": self.total_alerts,
            "highest_severity": self.highest_severity,
            "severity_counts": self.severity_counts,
            "rule_summaries": [s.to_dict() for s in self.rule_summaries],
            "alerts": [a.to_dict() for a in self.alerts],
        }
