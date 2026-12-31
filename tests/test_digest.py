"""Unit and CLI integration tests for Phase 11v executive digest briefing."""

from __future__ import annotations

import unittest

from event_intelligence.digest import (
    DigestAlertSummary,
    DigestCaseEntry,
    DigestCasesSummary,
    DigestCatalogSummary,
    DigestRetentionSummary,
    ExecutiveDigest,
)


class TestDigestDomainModels(unittest.TestCase):
    """Tests for executive digest dataclasses, properties, and serialization."""

    def test_executive_digest_serialization_and_issue_flags(self) -> None:
        cat_ok = DigestCatalogSummary(
            roots=("outputs/runs",),
            total_runs=2,
            healthy_runs=2,
            unhealthy_runs=0,
            total_events=5,
            total_tracks=12,
            total_insights=1,
            total_transitions=3,
            total_journeys=1,
            total_clips=2,
            audit_error_count=0,
            audit_warning_count=1,
            runs=({"run_id": "r1", "schema_ok": True},),
        )
        alerts = DigestAlertSummary(
            policy_id="default_alerts",
            policy_name="Default",
            total_alerts=2,
            severity_counts={"high": 1, "medium": 1},
            rule_counts={"dwell_long": 2},
            top_alerts=({"alert_id": "a1", "severity": "high"},),
        )
        cases_ok = DigestCasesSummary(
            cases_root="outputs/cases",
            total_cases=1,
            verified_cases=1,
            failed_cases=0,
            cases=(
                DigestCaseEntry(
                    case_id="case_1",
                    case_dir="outputs/cases/case_1",
                    ok=True,
                    checked_count=4,
                    error_count=0,
                ),
            ),
        )
        ret = DigestRetentionSummary(
            policy_id="default_ret",
            policy_name="Retention",
            total_artifacts=4,
            kept_count=2,
            held_count=1,
            prunable_count=1,
            total_bytes=10 * 1024 * 1024,
            reclaimable_bytes=2 * 1024 * 1024,
        )
        digest = ExecutiveDigest(
            title="Weekly Briefing",
            generated_at="2026-12-31T20:00:00+00:00",
            catalog=cat_ok,
            alerts=alerts,
            cases=cases_ok,
            retention=ret,
        )
        self.assertFalse(digest.has_issues)
        payload = digest.to_dict()
        self.assertEqual(payload["title"], "Weekly Briefing")
        self.assertFalse(payload["has_issues"])
        self.assertEqual(payload["retention"]["total_mb"], 10.0)
        self.assertEqual(payload["retention"]["reclaimable_mb"], 2.0)

        cases_bad = DigestCasesSummary(
            cases_root="outputs/cases",
            total_cases=1,
            verified_cases=0,
            failed_cases=1,
        )
        digest_bad = ExecutiveDigest(
            title="Weekly Briefing",
            generated_at="2026-12-31T20:00:00+00:00",
            catalog=cat_ok,
            cases=cases_bad,
        )
        self.assertTrue(digest_bad.has_issues)
        self.assertTrue(digest_bad.to_dict()["has_issues"])


if __name__ == "__main__":
    unittest.main()
