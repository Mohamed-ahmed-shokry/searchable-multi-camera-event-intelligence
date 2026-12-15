"""Unit and CLI integration tests for Phase 11u retention governance."""

from __future__ import annotations

import csv
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path

from event_intelligence.__main__ import main as cli_main
from event_intelligence.alerts import AlertEvaluationReport
from event_intelligence.cases import build_case_package
from event_intelligence.retention import (
    RETENTION_CSV_COLUMNS,
    RetentionPolicy,
    RetentionRule,
    discover_managed_artifacts,
    evaluate_retention_policy,
    generate_retention_markdown,
    load_retention_policy,
    validate_retention_policy,
    write_retention_artifacts,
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


def _set_mtime(path: Path, dt: datetime) -> None:
    ts = dt.timestamp()
    os.utime(path, (ts, ts))


def _make_run_dir(
    path: Path,
    *,
    modified_at: datetime,
    payload_bytes: int = 1024,
    legal_hold: bool = False,
    with_nested_cam: bool = False,
) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    db_file = path / "intelligence.db"
    db_file.write_bytes(b"x" * payload_bytes)
    _set_mtime(db_file, modified_at)
    if with_nested_cam:
        cam_dir = path / "cameras" / "cam_a"
        cam_dir.mkdir(parents=True, exist_ok=True)
        (cam_dir / "intelligence.db").write_bytes(b"child")
    if legal_hold:
        (path / ".legal_hold").write_text("hold\n", encoding="utf-8")
    return path


def _make_batch_dir(path: Path, *, modified_at: datetime) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    marker = path / "batch_report.json"
    marker.write_text('{"batch_id": "b1"}\n', encoding="utf-8")
    _set_mtime(marker, modified_at)
    # Nested run inside batch should NOT be double-counted as a standalone run
    nested = path / "runs" / "job_1"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "intelligence.db").write_bytes(b"nested")
    return path


def _make_case_dir(
    path: Path,
    *,
    modified_at: datetime,
    tamper: bool = False,
) -> Path:
    report = AlertEvaluationReport(
        policy_id="p1",
        policy_name="P1",
        roots=(),
        scanned_runs=0,
    )
    build_case_package(report, path, case_id=path.name)
    if tamper:
        (path / "case_dossier.md").write_text("tampered\n", encoding="utf-8")
    _set_mtime(path / "case_manifest.json", modified_at)
    return path


class TestManagedArtifactDiscovery(unittest.TestCase):
    """Tests for discover_managed_artifacts across runs, batches, and cases."""

    def test_discovers_all_kinds_without_double_counting_nested_dirs(self) -> None:
        now = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_run_dir(
                root / "runs" / "run_01",
                modified_at=now - timedelta(days=5),
                legal_hold=True,
                with_nested_cam=True,
            )
            _make_batch_dir(
                root / "batches" / "batch_01",
                modified_at=now - timedelta(days=10),
            )
            _make_case_dir(
                root / "cases" / "case_ok",
                modified_at=now - timedelta(days=2),
                tamper=False,
            )
            _make_case_dir(
                root / "cases" / "case_tampered",
                modified_at=now - timedelta(days=20),
                tamper=True,
            )

            found = discover_managed_artifacts([root], now=now)
            by_id = {a.artifact_id: a for a in found}
            self.assertEqual(
                set(by_id.keys()), {"run_01", "batch_01", "case_ok", "case_tampered"}
            )
            self.assertEqual(by_id["run_01"].kind, "run")
            self.assertTrue(by_id["run_01"].has_legal_hold)
            self.assertAlmostEqual(by_id["run_01"].age_days, 5.0, places=2)
            self.assertEqual(by_id["batch_01"].kind, "batch")
            self.assertTrue(by_id["case_ok"].verified_case)
            self.assertFalse(by_id["case_tampered"].verified_case)


class TestRetentionEngineEvaluationAndPruning(unittest.TestCase):
    """Tests for age, keep_latest, size quota, legal holds, and dry-run vs apply."""

    def test_age_keep_latest_legal_hold_and_apply_delete(self) -> None:
        now = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 3 runs: newest kept by keep_latest=1, old held by .legal_hold, old prunable
            r_new = _make_run_dir(
                root / "runs" / "run_new", modified_at=now - timedelta(days=40)
            )
            r_hold = _make_run_dir(
                root / "runs" / "run_hold",
                modified_at=now - timedelta(days=50),
                legal_hold=True,
            )
            r_old = _make_run_dir(
                root / "runs" / "run_old", modified_at=now - timedelta(days=45)
            )
            # 2 cases: verified old case protected by protect_verified_cases=True, tampered old case pruned
            c_ok = _make_case_dir(
                root / "cases" / "case_verified",
                modified_at=now - timedelta(days=400),
                tamper=False,
            )
            c_bad = _make_case_dir(
                root / "cases" / "case_tampered",
                modified_at=now - timedelta(days=400),
                tamper=True,
            )

            policy = RetentionPolicy(
                policy_id="test_age",
                name="Test Age Policy",
                rules=(
                    RetentionRule(kind="run", max_age_days=30, keep_latest=1),
                    RetentionRule(
                        kind="case",
                        max_age_days=30,
                        keep_latest=0,
                        protect_verified_cases=True,
                    ),
                ),
            )

            # Dry-run: nothing deleted
            dry = evaluate_retention_policy(policy, [root], dry_run=True, now=now)
            self.assertTrue(dry.dry_run)
            self.assertEqual(dry.deleted_count, 0)
            by_id = {d.artifact_id: d for d in dry.decisions}
            self.assertEqual(by_id["run_new"].decision, "keep")
            self.assertEqual(by_id["run_hold"].decision, "hold")
            self.assertEqual(by_id["run_old"].decision, "prune")
            self.assertEqual(by_id["case_verified"].decision, "hold")
            self.assertIn("verified_forensic_case", by_id["case_verified"].reasons)
            self.assertEqual(by_id["case_tampered"].decision, "prune")
            self.assertTrue(r_old.exists())
            self.assertTrue(c_bad.exists())

            # Apply: deletes ONLY run_old and case_tampered
            applied = evaluate_retention_policy(
                policy, [root], dry_run=False, apply_delete=True, now=now
            )
            self.assertFalse(applied.dry_run)
            self.assertEqual(applied.deleted_count, 2)
            self.assertGreater(applied.reclaimed_bytes, 0)
            self.assertTrue(r_new.exists())
            self.assertTrue(r_hold.exists())
            self.assertTrue(c_ok.exists())
            self.assertFalse(r_old.exists())
            self.assertFalse(c_bad.exists())

    def test_max_total_mb_quota_prunes_oldest_unprotected_runs(self) -> None:
        now = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Three 600 KB runs (total ~1.72 MB), all young (age <= 3 days)
            _make_run_dir(
                root / "runs" / "r1_newest",
                modified_at=now - timedelta(days=1),
                payload_bytes=600_000,
            )
            _make_run_dir(
                root / "runs" / "r2_mid",
                modified_at=now - timedelta(days=2),
                payload_bytes=600_000,
            )
            _make_run_dir(
                root / "runs" / "r3_oldest",
                modified_at=now - timedelta(days=3),
                payload_bytes=600_000,
            )
            policy = RetentionPolicy(
                policy_id="test_quota",
                name="Quota Policy",
                rules=(
                    RetentionRule(
                        kind="run", max_age_days=30, keep_latest=1, max_total_mb=1.2
                    ),
                ),
            )
            rep = evaluate_retention_policy(policy, [root], dry_run=True, now=now)
            by_id = {d.artifact_id: d for d in rep.decisions}
            self.assertEqual(by_id["r1_newest"].decision, "keep")
            self.assertEqual(by_id["r2_mid"].decision, "keep")
            self.assertEqual(by_id["r3_oldest"].decision, "prune")
            self.assertIn("exceeds_max_total_mb", by_id["r3_oldest"].reasons)


class TestRetentionReportAndArtifactExport(unittest.TestCase):
    """Tests for Markdown audit rendering and JSON/CSV/MD artifact export."""

    def test_write_retention_artifacts_json_csv_markdown(self) -> None:
        now = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_run_dir(root / "runs" / "r_new", modified_at=now - timedelta(days=1))
            _make_run_dir(root / "runs" / "r_old", modified_at=now - timedelta(days=60))
            policy = RetentionPolicy(
                policy_id="rep_pol",
                name="Report Policy",
                rules=(RetentionRule(kind="run", max_age_days=30, keep_latest=1),),
            )
            report = evaluate_retention_policy(policy, [root], dry_run=True, now=now)
            out = write_retention_artifacts(report, root / "audit_out")

            self.assertTrue(out["json"].is_file())
            self.assertTrue(out["csv"].is_file())
            self.assertTrue(out["markdown"].is_file())

            payload = json.loads(out["json"].read_text(encoding="utf-8"))
            self.assertEqual(payload["policy_id"], "rep_pol")
            self.assertEqual(payload["prune_candidate_count"], 1)

            with out["csv"].open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(tuple(reader.fieldnames or ()), RETENTION_CSV_COLUMNS)
                rows = list(reader)
            self.assertEqual(len(rows), 2)

            md = generate_retention_markdown(report)
            self.assertIn("Report Policy", md)
            self.assertIn("DRY-RUN", md)
            self.assertIn("r_old", md)


class TestRetentionCliIntegration(unittest.TestCase):
    """CLI integration tests for ``event-intelligence retention``."""

    def test_cli_validate_dry_run_fail_gate_and_apply(self) -> None:
        now = datetime.now(UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            policy_path = root / "ret.yaml"
            policy_path.write_text(
                "policy_id: cli_ret\n"
                "name: CLI Retention\n"
                "rules:\n"
                "  - kind: run\n"
                "    max_age_days: 7\n"
                "    keep_latest: 1\n",
                encoding="utf-8",
            )
            buf_val = io.StringIO()
            with redirect_stdout(buf_val):
                rc_val = cli_main(
                    [
                        "retention",
                        "--policy",
                        str(policy_path),
                        "--validate-only",
                        "--json",
                    ]
                )
            self.assertEqual(rc_val, 0)
            self.assertTrue(json.loads(buf_val.getvalue())["valid"])

            runs_root = root / "runs"
            r_new = _make_run_dir(
                runs_root / "run_new", modified_at=now - timedelta(days=1)
            )
            r_old = _make_run_dir(
                runs_root / "run_old", modified_at=now - timedelta(days=30)
            )

            # Dry-run with --fail-on-prunable -> exit 2, nothing deleted
            buf_dry = io.StringIO()
            with redirect_stdout(buf_dry):
                rc_dry = cli_main(
                    [
                        "retention",
                        "--policy",
                        str(policy_path),
                        "--roots",
                        str(runs_root),
                        "--fail-on-prunable",
                        "--output-dir",
                        str(root / "audit"),
                        "--json",
                    ]
                )
            self.assertEqual(rc_dry, 2)
            dry_payload = json.loads(buf_dry.getvalue())
            self.assertTrue(dry_payload["dry_run"])
            self.assertEqual(dry_payload["prune_candidate_count"], 1)
            self.assertEqual(dry_payload["deleted_count"], 0)
            self.assertTrue(r_old.exists())
            self.assertTrue((root / "audit" / "retention_audit.json").is_file())

            # --apply -> deletes run_old, keeps run_new
            buf_app = io.StringIO()
            with redirect_stdout(buf_app):
                rc_app = cli_main(
                    [
                        "retention",
                        "--policy",
                        str(policy_path),
                        "--roots",
                        str(runs_root),
                        "--apply",
                        "--json",
                    ]
                )
            self.assertEqual(rc_app, 0)
            app_payload = json.loads(buf_app.getvalue())
            self.assertFalse(app_payload["dry_run"])
            self.assertEqual(app_payload["deleted_count"], 1)
            self.assertTrue(r_new.exists())
            self.assertFalse(r_old.exists())
