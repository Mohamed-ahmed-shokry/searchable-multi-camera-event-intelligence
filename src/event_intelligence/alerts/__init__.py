"""Declarative YAML alert policy evaluation and offline incident triage."""

from __future__ import annotations

from event_intelligence.alerts.engine import evaluate_alert_policy
from event_intelligence.alerts.policy import load_alert_policy, validate_alert_policy
from event_intelligence.alerts.report import (
    ALERT_CSV_COLUMNS,
    generate_alert_triage_markdown,
    write_alert_artifacts,
)
from event_intelligence.alerts.types import (
    SEVERITY_RANK,
    VALID_ALERT_SEVERITIES,
    VALID_RULE_KINDS,
    AlertEvaluationReport,
    AlertPolicy,
    AlertRecord,
    AlertRule,
    RuleEvaluationSummary,
    normalize_severity,
)

__all__ = [
    "ALERT_CSV_COLUMNS",
    "SEVERITY_RANK",
    "VALID_ALERT_SEVERITIES",
    "VALID_RULE_KINDS",
    "AlertEvaluationReport",
    "AlertPolicy",
    "AlertRecord",
    "AlertRule",
    "RuleEvaluationSummary",
    "evaluate_alert_policy",
    "generate_alert_triage_markdown",
    "load_alert_policy",
    "normalize_severity",
    "validate_alert_policy",
    "write_alert_artifacts",
]
