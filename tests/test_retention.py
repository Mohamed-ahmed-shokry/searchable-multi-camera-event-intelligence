"""Unit and CLI integration tests for Phase 11u retention governance."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from event_intelligence.retention import (
    RetentionPolicy,
    RetentionRule,
    load_retention_policy,
    validate_retention_policy,
)


class TestRetentionPolicyLoadingAndValidation(unittest.TestCase):
    """Tests for YAML retention policy loading and structural validation."""

    def test_load_and_validate_default_policy(self) -> None:
        policy = load_retention_policy(Path("configs/retention_policy.yaml"))
        self.assertEqual(policy.policy_id, "default_cv_retention")
        self.assertEqual(len(policy.rules), 3)
        self.assertEqual(validate_retention_policy(policy), [])
        self.assertIsNotNone(policy.rule_for("run"))
        self.assertIsNotNone(policy.rule_for("batch"))
        self.assertIsNotNone(policy.rule_for("case"))

    def test_rejects_invalid_rule_values_and_duplicate_kinds(self) -> None:
        with self.assertRaises(ValueError):
            RetentionRule(kind="unknown")
        with self.assertRaises(ValueError):
            RetentionRule(kind="run", max_age_days=-1.0)
        with self.assertRaises(ValueError):
            RetentionRule(kind="run", keep_latest=-1)
        with self.assertRaises(ValueError):
            RetentionRule(kind="run", max_total_mb=0.0)

        dup_policy = RetentionPolicy(
            policy_id="dup",
            name="Dup Policy",
            rules=(
                RetentionRule(kind="run", max_age_days=10),
                RetentionRule(kind="run", max_age_days=20),
            ),
        )
        issues = validate_retention_policy(dup_policy)
        self.assertTrue(any("Duplicate" in i for i in issues))

        empty_policy = RetentionPolicy(policy_id="empty", name="Empty", rules=())
        self.assertTrue(validate_retention_policy(empty_policy))

    def test_load_missing_or_non_mapping_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                load_retention_policy(root / "missing.yaml")
            bad_yaml = root / "bad.yaml"
            bad_yaml.write_text("- not-a-mapping\n", encoding="utf-8")
            with self.assertRaises(TypeError):
                load_retention_policy(bad_yaml)
