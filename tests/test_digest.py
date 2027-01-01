"""Unit and CLI integration tests for Phase 11v executive digest briefing."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path

from event_intelligence.__main__ import main as cli_main
from event_intelligence.alerts import AlertEvaluationReport
from event_intelligence.cases import build_case_package
from event_intelligence.digest import (
    DIGEST_RUNS_CSV_COLUMNS,
    DigestAlertSummary,
    DigestCaseEntry,
    DigestCasesSummary,
    DigestCatalogSummary,
    DigestRetentionSummary,
    ExecutiveDigest,
    discover_case_dirs,
    generate_digest_html,
    generate_digest_markdown,
    summarize_alerts,
    summarize_cases,
    summarize_catalog,
    summarize_retention,
    write_digest_artifacts,
)
from event_intelligence.storage.search_events import SCHEMA_DDL


def _create_sample_run(run_dir: Path, *, event_type: str = "dwell_time_event") -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    db_path = run_dir / "intelligence.db"
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.executescript(SCHEMA_DDL)
        conn.execute(
            "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("cam_a", "a.mp4", 10.0, 640, 480, 100, ""),
        )
        conn.execute(
            "INSERT INTO events "
            "(event_id, camera_id, event_type, track_id, zone_id, "
            "start_time, end_time, duration_seconds, "
            "snapshot_path, crop_path, video_clip_path, storyboard_path) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "evt_1",
                "cam_a",
                event_type,
                1,
                "lobby",
                0.0,
                12.0,
                12.0,
                "",
                "",
                "",
                "",
            ),
        )
        conn.commit()
    return run_dir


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


class TestDigestCatalogAndAlertsCollectors(unittest.TestCase):
    """Tests for catalog and alert digest collectors against temporary SQLite runs."""

    def test_summarize_catalog_and_alerts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs_root = root / "runs"
            _create_sample_run(runs_root / "run_alpha")

            cat = summarize_catalog([runs_root])
            self.assertEqual(cat.total_runs, 1)
            self.assertEqual(cat.healthy_runs, 1)
            self.assertEqual(cat.total_events, 1)

            policy_path = root / "alert_policy.yaml"
            policy_path.write_text(
                "policy_id: test_alerts\n"
                "name: Test Alerts\n"
                "rules:\n"
                "  - rule_id: r_dwell\n"
                "    name: Long Dwell\n"
                "    kind: event\n"
                "    severity: high\n"
                "    event_type: dwell_time_event\n"
                "    min_duration: 5.0\n",
                encoding="utf-8",
            )
            alerts = summarize_alerts(policy_path, [runs_root])
            self.assertEqual(alerts.policy_id, "test_alerts")
            self.assertEqual(alerts.total_alerts, 1)
            self.assertEqual(alerts.severity_counts.get("high"), 1)
            self.assertEqual(alerts.rule_counts.get("r_dwell"), 1)
            self.assertEqual(len(alerts.top_alerts), 1)


class TestDigestCasesAndRetentionCollectors(unittest.TestCase):
    """Tests for forensic case verification and dry-run retention collectors."""

    def test_summarize_cases_and_retention(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases_root = root / "cases"
            valid_case = cases_root / "case_ok"
            empty_report = AlertEvaluationReport(
                policy_id="p1",
                policy_name="Policy 1",
                roots=(str(root),),
                scanned_runs=1,
            )
            build_case_package(empty_report, valid_case, case_id="case_ok")

            tampered_case = cases_root / "case_bad"
            build_case_package(empty_report, tampered_case, case_id="case_bad")
            (tampered_case / "alerts.csv").write_text("tampered\n", encoding="utf-8")

            discovered = discover_case_dirs(cases_root)
            self.assertEqual([p.name for p in discovered], ["case_bad", "case_ok"])

            cases_summary = summarize_cases(cases_root)
            self.assertEqual(cases_summary.total_cases, 2)
            self.assertEqual(cases_summary.verified_cases, 1)
            self.assertEqual(cases_summary.failed_cases, 1)
            self.assertNotIn("\\", cases_summary.cases_root)
            for entry in cases_summary.cases:
                self.assertNotIn("\\", entry.case_dir)

            runs_root = root / "runs"
            _create_sample_run(runs_root / "run_1")
            _create_sample_run(runs_root / "run_2")

            ret_policy = root / "retention_policy.yaml"
            ret_policy.write_text(
                "policy_id: test_ret\n"
                "name: Test Retention\n"
                "rules:\n"
                "  - kind: run\n"
                "    keep_latest: 1\n"
                "    max_age_days: 0\n"
                "    enabled: true\n",
                encoding="utf-8",
            )
            ret = summarize_retention(ret_policy, [runs_root])
            self.assertEqual(ret.policy_id, "test_ret")
            self.assertEqual(ret.total_artifacts, 2)
            self.assertEqual(ret.kept_count, 1)
            self.assertEqual(ret.prunable_count, 1)
            # Dry-run safety: both run directories remain on disk
            self.assertTrue((runs_root / "run_1").is_dir())
            self.assertTrue((runs_root / "run_2").is_dir())


class TestDigestReportRenderingAndExport(unittest.TestCase):
    """Tests for Markdown briefing rendering and JSON/CSV/Markdown export."""

    def test_markdown_and_write_digest_artifacts(self) -> None:
        digest = ExecutiveDigest(
            title="Nightly Briefing",
            generated_at="2026-12-31T21:00:00+00:00",
            catalog=DigestCatalogSummary(
                roots=("outputs/runs",),
                total_runs=1,
                healthy_runs=1,
                total_events=3,
                total_tracks=5,
                total_insights=1,
                total_journeys=1,
                total_clips=2,
                runs=(
                    {
                        "run_id": "run_alpha",
                        "camera_count": 2,
                        "event_count": 3,
                        "track_count": 5,
                        "insight_count": 1,
                        "transition_count": 2,
                        "journey_count": 1,
                        "clip_count": 2,
                        "schema_ok": True,
                        "has_analytics": True,
                        "has_report": True,
                    },
                ),
            ),
            alerts=DigestAlertSummary(
                policy_id="default_alerts",
                policy_name="Default Alerts",
                total_alerts=2,
                severity_counts={"high": 2},
                top_alerts=(
                    {
                        "alert_id": "alt_001",
                        "severity": "high",
                        "rule_id": "dwell_rule",
                        "run_id": "run_alpha",
                        "hit_count": 2,
                        "summary": "Long dwell detected",
                    },
                ),
            ),
            cases=DigestCasesSummary(
                cases_root="outputs/cases",
                total_cases=1,
                verified_cases=1,
                failed_cases=0,
                cases=(
                    DigestCaseEntry(
                        case_id="case_001",
                        case_dir="outputs/cases/case_001",
                        ok=True,
                        checked_count=3,
                        error_count=0,
                    ),
                ),
            ),
            retention=DigestRetentionSummary(
                policy_id="default_ret",
                policy_name="Default Retention",
                total_artifacts=3,
                kept_count=2,
                held_count=1,
                prunable_count=0,
                total_bytes=4 * 1024 * 1024,
                reclaimable_bytes=0,
            ),
        )
        md = generate_digest_markdown(digest)
        self.assertIn("# Nightly Briefing", md)
        self.assertIn("**HEALTHY**", md)
        self.assertIn("xychart-beta", md)
        self.assertIn("`alt_001`", md)
        self.assertIn("`case_001`", md)
        self.assertIn("VERIFIED", md)
        self.assertIn("4.00 MB total", md)

        with tempfile.TemporaryDirectory() as tmp:
            paths = write_digest_artifacts(digest, Path(tmp) / "digest_out")
            self.assertTrue(paths["json"].is_file())
            self.assertTrue(paths["csv"].is_file())
            self.assertTrue(paths["markdown"].is_file())
            self.assertTrue(paths["html"].is_file())

            payload = json.loads(paths["json"].read_text(encoding="utf-8"))
            self.assertEqual(payload["title"], "Nightly Briefing")
            self.assertEqual(payload["catalog"]["total_runs"], 1)

            with paths["csv"].open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(
                    tuple(reader.fieldnames or ()), DIGEST_RUNS_CSV_COLUMNS
                )
                rows = list(reader)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["run_id"], "run_alpha")

    def test_html_briefing_is_self_contained_and_escaped(self) -> None:
        digest = ExecutiveDigest(
            title='Briefing <script>alert("xss")</script>',
            generated_at="2027-01-01T00:00:00+00:00",
            catalog=DigestCatalogSummary(
                roots=("outputs/runs",),
                total_runs=1,
                healthy_runs=1,
                total_events=2,
                runs=(
                    {
                        "run_id": "run_1",
                        "camera_count": 1,
                        "event_count": 2,
                        "track_count": 1,
                        "insight_count": 0,
                        "journey_count": 0,
                        "clip_count": 0,
                        "schema_ok": True,
                    },
                ),
            ),
            alerts=DigestAlertSummary(
                policy_id="pol_1",
                policy_name="Policy <b>bold</b>",
                total_alerts=3,
                severity_counts={"high": 2, "medium": 1},
                top_alerts=(
                    {
                        "alert_id": "a1",
                        "severity": "high",
                        "rule_id": "r1",
                        "run_id": "run_1",
                        "hit_count": 2,
                        "summary": '<img src=x onerror="bad()">',
                    },
                ),
            ),
            cases=DigestCasesSummary(
                cases_root="outputs/cases",
                total_cases=1,
                verified_cases=1,
                failed_cases=0,
                cases=(
                    DigestCaseEntry(
                        case_id="case_001",
                        case_dir="outputs/cases/case_001",
                        ok=True,
                        checked_count=2,
                        error_count=0,
                    ),
                ),
            ),
            retention=DigestRetentionSummary(
                policy_id="ret_1",
                policy_name="Retention",
                total_artifacts=4,
                kept_count=2,
                held_count=1,
                prunable_count=1,
                total_bytes=10 * 1024 * 1024,
                reclaimable_bytes=2 * 1024 * 1024,
            ),
        )
        html = generate_digest_html(digest)
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn('<svg class="chart"', html)
        self.assertIn("HEALTHY", html)
        self.assertIn("VERIFIED", html)
        self.assertIn("2.00 MB", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img src=x", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("&lt;img src=x onerror=&quot;bad()&quot;&gt;", html)


class TestDigestCliIntegration(unittest.TestCase):
    """CLI integration tests for ``event-intelligence digest``."""

    def test_cli_json_export_and_fail_on_issues_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs_root = root / "runs"
            _create_sample_run(runs_root / "run_ok")
            out_dir = root / "digest_out"

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(
                    [
                        "digest",
                        "--title",
                        "CLI Digest",
                        "--roots",
                        str(runs_root),
                        "--output-dir",
                        str(out_dir),
                        "--fail-on-issues",
                        "--json",
                    ]
                )
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["title"], "CLI Digest")
            self.assertFalse(payload["has_issues"])
            self.assertTrue((out_dir / "digest.json").is_file())
            self.assertTrue((out_dir / "digest_runs.csv").is_file())
            self.assertTrue((out_dir / "digest.md").is_file())

            # Introduce a tampered case to trigger exit code 2
            cases_root = root / "cases"
            bad_case = cases_root / "bad_case"
            build_case_package(
                AlertEvaluationReport(
                    policy_id="p1",
                    policy_name="P1",
                    roots=(str(runs_root),),
                    scanned_runs=1,
                ),
                bad_case,
                case_id="bad_case",
            )
            (bad_case / "alerts.csv").write_text("corrupted\n", encoding="utf-8")

            buf_fail = io.StringIO()
            with redirect_stdout(buf_fail):
                rc_fail = cli_main(
                    [
                        "digest",
                        "--roots",
                        str(runs_root),
                        "--cases-root",
                        str(cases_root),
                        "--fail-on-issues",
                    ]
                )
            self.assertEqual(rc_fail, 2)
            self.assertIn("cases: 0/1 verified", buf_fail.getvalue())


if __name__ == "__main__":
    unittest.main()
