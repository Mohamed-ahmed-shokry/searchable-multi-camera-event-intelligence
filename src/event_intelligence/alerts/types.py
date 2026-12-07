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
