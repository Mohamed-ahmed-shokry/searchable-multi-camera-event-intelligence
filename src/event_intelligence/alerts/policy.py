"""YAML alert policy loading and structural validation."""

from __future__ import annotations

from pathlib import Path

import yaml

from event_intelligence.alerts.types import AlertPolicy


def validate_alert_policy(policy: AlertPolicy) -> list[str]:
    """Validate an ``AlertPolicy`` and return a list of human-readable error strings."""
    errors: list[str] = []
    if not policy.rules:
        errors.append("Policy must define at least one alert rule.")
        return errors

    seen_ids: set[str] = set()
    for rule in policy.rules:
        if rule.rule_id in seen_ids:
            errors.append(f"Duplicate rule_id {rule.rule_id!r}.")
        seen_ids.add(rule.rule_id)

        if rule.kind == "event" and (
            rule.insight_type is not None
            or rule.min_insight_severity is not None
            or rule.min_hops is not None
            or rule.min_peak_occupancy is not None
        ):
            errors.append(
                f"Rule {rule.rule_id!r} (kind='event') sets fields reserved for other rule kinds."
            )
        elif rule.kind == "insight" and (
            rule.event_type is not None
            or rule.min_hops is not None
            or rule.min_peak_occupancy is not None
        ):
            errors.append(
                f"Rule {rule.rule_id!r} (kind='insight') sets fields reserved for other rule kinds."
            )
        elif rule.kind == "journey" and (
            rule.event_type is not None
            or rule.insight_type is not None
            or rule.min_peak_occupancy is not None
        ):
            errors.append(
                f"Rule {rule.rule_id!r} (kind='journey') sets fields reserved for other rule kinds."
            )
        elif (
            rule.kind == "zone_occupancy"
            and rule.min_peak_occupancy is None
            and rule.min_total_dwell_seconds is None
        ):
            errors.append(
                f"Rule {rule.rule_id!r} (kind='zone_occupancy') must set "
                "min_peak_occupancy and/or min_total_dwell_seconds."
            )

    return errors


def load_alert_policy(path: str | Path) -> AlertPolicy:
    """Load and validate an ``AlertPolicy`` from a YAML file."""
    policy_path = Path(path)
    if not policy_path.is_file():
        raise FileNotFoundError(f"Alert policy file not found: {policy_path}")

    with policy_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)

    if raw is None:
        raise ValueError(f"Alert policy file is empty: {policy_path}")
    if not isinstance(raw, dict):
        raise TypeError(f"Alert policy file must contain a YAML mapping: {policy_path}")

    policy = AlertPolicy.from_dict(raw)
    errors = validate_alert_policy(policy)
    if errors:
        joined = "; ".join(errors)
        raise ValueError(f"Invalid alert policy {policy_path}: {joined}")
    return policy
