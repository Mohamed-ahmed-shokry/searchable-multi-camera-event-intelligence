"""Unit and CLI integration tests for Phase 11s declarative alert policies."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path

from event_intelligence.__main__ import main as cli_main
from event_intelligence.alerts import (
    ALERT_CSV_COLUMNS,
    AlertPolicy,
    AlertRule,
    evaluate_alert_policy,
    generate_alert_triage_markdown,
    load_alert_policy,
    validate_alert_policy,
    write_alert_artifacts,
)
from event_intelligence.storage.search_events import SCHEMA_DDL


def _create_alert_test_run(
    run_dir: Path,
    *,
    cameras: list[str] | None = None,
    events: list[tuple] | None = None,
    insights: list[tuple] | None = None,
    journeys: list[tuple] | None = None,
    zone_counts: list[dict] | None = None,
    multicam_analytics: dict[str, list[dict]] | None = None,
) -> Path:
    """Create a synthetic pipeline run directory with SQLite and analytics JSON."""
    run_dir.mkdir(parents=True, exist_ok=True)
    if multicam_analytics is not None:
        for cam_id, zones in multicam_analytics.items():
            cam_dir = run_dir / "cameras" / cam_id
            cam_dir.mkdir(parents=True, exist_ok=True)
            (cam_dir / "analytics_summary.json").write_text(
                json.dumps({"zone_counts": zones}), encoding="utf-8"
            )
    elif zone_counts is not None:
        (run_dir / "analytics_summary.json").write_text(
            json.dumps({"zone_counts": zone_counts}), encoding="utf-8"
        )

    db_path = run_dir / "intelligence.db"
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.executescript(SCHEMA_DDL)
        for cam in cameras or ["cam_a"]:
            conn.execute(
                "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
                (cam, f"{cam}.mp4", 10.0, 640, 480, 100, "2026-12-07T00:00:00Z"),
            )
        for ev in events or []:
            conn.execute(
                "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ev,
            )
            for raw_path in ev[8:12]:
                if raw_path:
                    target = run_dir / raw_path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(b"fake-evidence")
        for ins in insights or []:
            conn.execute(
                "INSERT INTO insights VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ins,
            )
        for jr in journeys or []:
            conn.execute(
                "INSERT INTO cross_camera_journeys VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                jr,
            )
        conn.commit()
    return run_dir


class TestAlertPolicyValidation(unittest.TestCase):
    """Tests for YAML alert policy loading and structural validation."""

    def test_load_default_repo_alert_policy(self) -> None:
        policy = load_alert_policy(Path("configs/alert_policy.yaml"))
        self.assertEqual(policy.policy_id, "default_surveillance_triage")
        self.assertEqual(len(policy.rules), 4)
        self.assertEqual(validate_alert_policy(policy), [])

    def test_rejects_duplicate_rule_ids_and_incompatible_fields(self) -> None:
        dup_policy = AlertPolicy(
            policy_id="dup_test",
            name="Duplicate Test",
            rules=(
                AlertRule("r1", "First", "event", "high", event_type="zone_entry"),
                AlertRule("r1", "Second", "event", "low", event_type="zone_exit"),
            ),
        )
        errors = validate_alert_policy(dup_policy)
        self.assertTrue(any("Duplicate rule_id" in e for e in errors))

        bad_occ = AlertPolicy(
            policy_id="occ_test",
            name="Bad Occupancy",
            rules=(AlertRule("r_occ", "No Threshold", "zone_occupancy", "medium"),),
        )
        occ_errors = validate_alert_policy(bad_occ)
        self.assertTrue(any("min_peak_occupancy" in e for e in occ_errors))

        bad_cross = AlertPolicy(
            policy_id="cross_test",
            name="Bad Cross Fields",
            rules=(AlertRule("r_bad", "Bad Event", "event", "high", min_hops=2),),
        )
        self.assertTrue(validate_alert_policy(bad_cross))

    def test_invalid_yaml_file_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_yaml = Path(tmp) / "empty.yaml"
            bad_yaml.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_alert_policy(bad_yaml)
            with self.assertRaises(FileNotFoundError):
                load_alert_policy(Path(tmp) / "missing.yaml")


class TestAlertEventAndInsightEvaluation(unittest.TestCase):
    """Tests for event/insight evaluation, cooldown coalescing, and min_count."""

    def test_event_cooldown_coalescing_and_evidence_deduplication(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_alert_test_run(
                root / "run_1",
                cameras=["cam_a"],
                events=[
                    (
                        "evt_1",
                        "cam_a",
                        "dwell_time_event",
                        7,
                        "aisle",
                        1.0,
                        6.0,
                        5.0,
                        "snapshots/e1.jpg",
                        "crops/e1.jpg",
                        "clips/e1.mp4",
                        "",
                    ),
                    (
                        "evt_2",
                        "cam_a",
                        "dwell_time_event",
                        7,
                        "aisle",
                        12.0,
                        18.0,
                        6.0,
                        "snapshots/e2.jpg",
                        "crops/e2.jpg",
                        "clips/e2.mp4",
                        "",
                    ),
                    (
                        "evt_3",
                        "cam_a",
                        "dwell_time_event",
                        7,
                        "aisle",
                        60.0,
                        67.0,
                        7.0,
                        "snapshots/e3.jpg",
                        "crops/e3.jpg",
                        "",
                        "",
                    ),
                ],
            )
            policy = AlertPolicy(
                policy_id="dwell_coalesce",
                name="Dwell Coalesce",
                rules=(
                    AlertRule(
                        rule_id="dwell_5s",
                        name="Long Dwell",
                        kind="event",
                        severity="medium",
                        event_type="dwell_time_event",
                        min_duration=5.0,
                        cooldown_seconds=10.0,
                    ),
                ),
            )
            report = evaluate_alert_policy(policy, [root])
            self.assertEqual(report.scanned_runs, 1)
            self.assertEqual(report.total_alerts, 2)
            first, second = report.alerts
            self.assertEqual(first.hit_count, 2)
            self.assertEqual(first.source_ids, ("evt_1", "evt_2"))
            self.assertEqual(len(first.evidence_snapshots), 2)
            self.assertEqual(len(first.evidence_clips), 2)
            self.assertAlmostEqual(first.end_time, 18.0)
            self.assertEqual(second.hit_count, 1)
            self.assertEqual(second.source_ids, ("evt_3",))
            self.assertEqual(report.rule_summaries[0].raw_matches, 3)
            self.assertEqual(report.rule_summaries[0].suppressed_matches, 1)

    def test_insight_severity_threshold_and_disabled_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_alert_test_run(
                root / "run_ins",
                cameras=["cam_a"],
                insights=[
                    (
                        "ins_low",
                        "cam_a",
                        "loitering",
                        "low",
                        1,
                        "lobby",
                        1.0,
                        10.0,
                        9.0,
                        "Minor linger",
                        "",
                        "",
                        "",
                        "",
                        "{}",
                    ),
                    (
                        "ins_crit",
                        "cam_a",
                        "loitering",
                        "critical",
                        2,
                        "vault",
                        5.0,
                        45.0,
                        40.0,
                        "Critical loitering in vault",
                        "",
                        "",
                        "",
                        "",
                        "{}",
                    ),
                ],
            )
            policy = AlertPolicy(
                policy_id="ins_policy",
                name="Insight Policy",
                rules=(
                    AlertRule(
                        rule_id="high_ins",
                        name="High/Critical Insights",
                        kind="insight",
                        severity="critical",
                        min_insight_severity="high",
                    ),
                    AlertRule(
                        rule_id="disabled_rule",
                        name="Disabled",
                        kind="insight",
                        severity="low",
                        enabled=False,
                    ),
                ),
            )
            report = evaluate_alert_policy(policy, [root])
            self.assertEqual(report.total_alerts, 1)
            self.assertEqual(report.alerts[0].source_ids, ("ins_crit",))
            self.assertEqual(report.highest_severity, "critical")
            self.assertTrue(report.exceeds_severity("high"))
            self.assertFalse(report.rule_summaries[1].enabled)


class TestAlertJourneyAndZoneOccupancy(unittest.TestCase):
    """Tests for cross-camera journey and single/multi-camera zone occupancy rules."""

    def test_journey_and_multicam_zone_occupancy_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_alert_test_run(
                root / "run_multicam",
                cameras=["cam_entrance", "cam_aisle"],
                journeys=[
                    (
                        "jr_0001",
                        "test_topo",
                        2,
                        json.dumps(["cam_entrance", "cam_aisle"]),
                        1.0,
                        12.0,
                        11.0,
                        0.85,
                        "[]",
                    )
                ],
                multicam_analytics={
                    "cam_entrance": [
                        {
                            "zone_id": "entry_hall",
                            "peak_occupancy": 4,
                            "total_dwell_seconds": 28.5,
                        }
                    ],
                    "cam_aisle": [
                        {
                            "zone_id": "aisle_1",
                            "peak_occupancy": 1,
                            "total_dwell_seconds": 3.0,
                        }
                    ],
                },
            )
            policy = AlertPolicy(
                policy_id="mc_policy",
                name="Multi-Cam Policy",
                rules=(
                    AlertRule(
                        rule_id="jr_rule",
                        name="Multi-Hop Journey",
                        kind="journey",
                        severity="low",
                        min_hops=2,
                        min_confidence=0.5,
                    ),
                    AlertRule(
                        rule_id="occ_rule",
                        name="High Occupancy",
                        kind="zone_occupancy",
                        severity="high",
                        min_peak_occupancy=3,
                    ),
                ),
            )
            report = evaluate_alert_policy(policy, [root])
            self.assertEqual(report.total_alerts, 2)
            # Ordered by descending severity: high (occ_rule) before low (jr_rule)
            self.assertEqual(report.alerts[0].rule_id, "occ_rule")
            self.assertEqual(report.alerts[0].camera_id, "cam_entrance")
            self.assertEqual(report.alerts[0].zone_id, "entry_hall")
            self.assertEqual(report.alerts[1].rule_id, "jr_rule")
            self.assertEqual(report.alerts[1].source_ids, ("jr_0001",))


class TestAlertReportingAndArtifacts(unittest.TestCase):
    """Tests for Markdown triage rendering and JSON/CSV/MD artifact writers."""

    def test_triage_markdown_and_artifact_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_alert_test_run(
                root / "run_report",
                cameras=["cam_a"],
                events=[
                    (
                        "evt_99",
                        "cam_a",
                        "dwell_time_event",
                        4,
                        "counter",
                        2.0,
                        14.0,
                        12.0,
                        "snapshots/evt_99_4.jpg",
                        "crops/evt_99_4.jpg",
                        "clips/evt_99_4.mp4",
                        "",
                    )
                ],
            )
            policy = AlertPolicy(
                policy_id="rep_policy",
                name="Report Test Policy",
                rules=(
                    AlertRule(
                        rule_id="dwell_rule",
                        name="Counter Dwell",
                        kind="event",
                        severity="high",
                        event_type="dwell_time_event",
                        min_duration=10.0,
                    ),
                ),
            )
            report = evaluate_alert_policy(policy, [root])
            md = generate_alert_triage_markdown(report)
            self.assertIn("# Alert Triage Report — Report Test Policy", md)
            self.assertIn("### HIGH (1)", md)
            self.assertIn("[snapshot](", md)
            self.assertIn("[clip](", md)

            out_dir = root / "alert_exports"
            paths = write_alert_artifacts(report, out_dir)
            self.assertTrue(paths["json"].is_file())
            self.assertTrue(paths["csv"].is_file())
            self.assertTrue(paths["markdown"].is_file())

            payload = json.loads(paths["json"].read_text(encoding="utf-8"))
            self.assertEqual(payload["total_alerts"], 1)
            self.assertEqual(payload["highest_severity"], "high")

            with paths["csv"].open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(tuple(rows[0].keys()), ALERT_CSV_COLUMNS)
            self.assertEqual(rows[0]["rule_id"], "dwell_rule")


class TestAlertsCliIntegration(unittest.TestCase):
    """CLI integration tests for ``event-intelligence alerts``."""

    def test_cli_validate_evaluate_and_fail_on_severity_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_alert_test_run(
                root / "run_cli",
                cameras=["cam_a"],
                events=[
                    (
                        "evt_1",
                        "cam_a",
                        "dwell_time_event",
                        1,
                        "lobby",
                        0.0,
                        8.0,
                        8.0,
                        "snapshots/e1.jpg",
                        "crops/e1.jpg",
                        "",
                        "",
                    )
                ],
            )
            policy_path = root / "policy.yaml"
            policy_path.write_text(
                (
                    "policy_id: cli_policy\n"
                    "name: CLI Policy\n"
                    "rules:\n"
                    "  - rule_id: dwell_med\n"
                    "    name: Medium Dwell\n"
                    "    kind: event\n"
                    "    severity: high\n"
                    "    event_type: dwell_time_event\n"
                    "    min_duration: 5.0\n"
                ),
                encoding="utf-8",
            )

            # 1. --validate-only
            buf_val = io.StringIO()
            with redirect_stdout(buf_val):
                rc_val = cli_main(
                    [
                        "alerts",
                        "--policy",
                        str(policy_path),
                        "--validate-only",
                        "--json",
                    ]
                )
            self.assertEqual(rc_val, 0)
            self.assertTrue(json.loads(buf_val.getvalue())["valid"])

            # 2. Evaluate with --fail-on-severity high -> exit 2
            out_dir = root / "out"
            buf_fail = io.StringIO()
            with redirect_stdout(buf_fail):
                rc_fail = cli_main(
                    [
                        "alerts",
                        "--policy",
                        str(policy_path),
                        "--roots",
                        str(root),
                        "--output-dir",
                        str(out_dir),
                        "--fail-on-severity",
                        "high",
                        "--json",
                    ]
                )
            self.assertEqual(rc_fail, 2)
            payload = json.loads(buf_fail.getvalue())
            self.assertEqual(payload["total_alerts"], 1)
            self.assertTrue((out_dir / "alerts.json").is_file())
            self.assertTrue((out_dir / "alerts.csv").is_file())
            self.assertTrue((out_dir / "alert_triage_report.md").is_file())

            # 3. Evaluate with --fail-on-severity critical -> exit 0
            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = cli_main(
                    [
                        "alerts",
                        "--policy",
                        str(policy_path),
                        "--roots",
                        str(root),
                        "--fail-on-severity",
                        "critical",
                    ]
                )
            self.assertEqual(rc_ok, 0)

            # 4. Missing policy file -> exit 2 with error on stderr
            err = io.StringIO()
            with redirect_stderr(err):
                rc_err = cli_main(
                    ["alerts", "--policy", str(root / "nonexistent.yaml")]
                )
            self.assertEqual(rc_err, 2)
            self.assertIn("error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
