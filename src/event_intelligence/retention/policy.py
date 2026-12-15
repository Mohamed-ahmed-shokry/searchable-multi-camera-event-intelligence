"""YAML loader and structural validator for declarative retention policies."""

from __future__ import annotations

from pathlib import Path

import yaml

from event_intelligence.retention.types import RetentionPolicy


def load_retention_policy(path: str | Path) -> RetentionPolicy:
    """Load and parse a declarative YAML retention policy file."""
    policy_path = Path(path)
    if not policy_path.is_file():
        raise FileNotFoundError(f"Retention policy file not found: {policy_path}")
    raw = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError("Retention policy YAML root must be a mapping")
    return RetentionPolicy.from_dict(raw)


def validate_retention_policy(policy: RetentionPolicy) -> list[str]:
    """Validate structural invariants of a RetentionPolicy. Returns list of issues."""
    issues: list[str] = []
    if not policy.rules:
        issues.append("Retention policy must define at least one rule")
        return issues

    seen_kinds: set[str] = set()
    for rule in policy.rules:
        if rule.kind in seen_kinds:
            issues.append(f"Duplicate retention rule for artifact kind '{rule.kind}'")
        seen_kinds.add(rule.kind)

        if (
            rule.enabled
            and rule.max_age_days is None
            and rule.max_total_mb is None
            and rule.keep_latest == 0
        ):
            issues.append(
                f"Enabled rule '{rule.kind}' must specify max_age_days, max_total_mb, "
                "or a non-zero keep_latest"
            )
    return issues
