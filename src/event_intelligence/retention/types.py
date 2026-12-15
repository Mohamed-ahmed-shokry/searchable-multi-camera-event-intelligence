"""Domain types for declarative retention governance and artifact lifecycle pruning."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

VALID_ARTIFACT_KINDS: frozenset[str] = frozenset({"run", "batch", "case"})
VALID_RETENTION_DECISIONS: frozenset[str] = frozenset({"keep", "prune", "hold"})


def normalize_artifact_kind(value: str) -> str:
    """Validate and normalize an artifact kind label."""
    cleaned = str(value).strip().lower()
    if cleaned not in VALID_ARTIFACT_KINDS:
        raise ValueError(
            f"artifact kind must be one of {sorted(VALID_ARTIFACT_KINDS)}, got {value!r}"
        )
    return cleaned


@dataclass(frozen=True, slots=True)
class RetentionRule:
    """Declarative retention thresholds and legal-hold protections for one artifact kind."""

    kind: str
    max_age_days: float | None = None
    keep_latest: int = 1
    max_total_mb: float | None = None
    protect_verified_cases: bool = True
    hold_marker_filename: str = ".legal_hold"
    enabled: bool = True

    def __post_init__(self) -> None:
        normalize_artifact_kind(self.kind)
        if self.max_age_days is not None and self.max_age_days < 0.0:
            raise ValueError("max_age_days must be >= 0.0")
        if self.keep_latest < 0:
            raise ValueError("keep_latest must be >= 0")
        if self.max_total_mb is not None and self.max_total_mb <= 0.0:
            raise ValueError("max_total_mb must be > 0.0")
        if not self.hold_marker_filename.strip():
            raise ValueError("hold_marker_filename must be non-empty")

    def to_dict(self) -> dict[str, Any]:
        """Serialize retention rule to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RetentionRule:
        """Instantiate a RetentionRule from a parsed YAML/JSON mapping."""
        if not isinstance(data, Mapping):
            raise TypeError("Each retention rule must be a mapping")
        return cls(
            kind=normalize_artifact_kind(str(data.get("kind", ""))),
            max_age_days=(
                float(data["max_age_days"])
                if data.get("max_age_days") is not None
                else None
            ),
            keep_latest=int(data.get("keep_latest", 1)),
            max_total_mb=(
                float(data["max_total_mb"])
                if data.get("max_total_mb") is not None
                else None
            ),
            protect_verified_cases=bool(data.get("protect_verified_cases", True)),
            hold_marker_filename=str(
                data.get("hold_marker_filename", ".legal_hold")
            ).strip(),
            enabled=bool(data.get("enabled", True)),
        )


@dataclass(frozen=True, slots=True)
class RetentionPolicy:
    """Declarative collection of retention rules governing managed CV artifacts."""

    policy_id: str
    name: str
    description: str = ""
    rules: tuple[RetentionRule, ...] = ()

    def __post_init__(self) -> None:
        if not self.policy_id.strip():
            raise ValueError("policy_id must be non-empty")
        if not self.name.strip():
            raise ValueError("name must be non-empty")

    def rule_for(self, kind: str) -> RetentionRule | None:
        """Return the rule matching ``kind``, or None if not configured."""
        target = normalize_artifact_kind(kind)
        for rule in self.rules:
            if rule.kind == target:
                return rule
        return None

    def to_dict(self) -> dict[str, Any]:
        """Serialize policy to a JSON-compatible dictionary."""
        return {
            "policy_id": self.policy_id,
            "name": self.name,
            "description": self.description,
            "rules": [r.to_dict() for r in self.rules],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RetentionPolicy:
        """Instantiate a RetentionPolicy from a parsed YAML/JSON mapping."""
        if not isinstance(data, Mapping):
            raise TypeError("Retention policy document must be a mapping")
        raw_rules = data.get("rules", [])
        if not isinstance(raw_rules, list):
            raise TypeError("'rules' must be a list of rule mappings")
        return cls(
            policy_id=str(data.get("policy_id", "")).strip(),
            name=str(data.get("name", "")).strip(),
            description=str(data.get("description", "")).strip(),
            rules=tuple(RetentionRule.from_dict(item) for item in raw_rules),
        )
