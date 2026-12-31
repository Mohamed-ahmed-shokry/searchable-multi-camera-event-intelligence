"""Unit and CLI integration tests for event_intelligence.doctor (Phase 11w)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from event_intelligence.doctor import (
    DoctorCheck,
    DoctorReport,
    check_artifact_roots,
    check_configs_directory,
    check_core_dependencies,
    check_python_runtime,
    format_doctor_text,
    generate_doctor_markdown,
    run_doctor_checks,
    write_doctor_artifacts,
)
from event_intelligence.doctor.__main__ import main as doctor_main


class TestDoctorTypes(unittest.TestCase):
    """Tests for DoctorCheck and DoctorReport domain models."""

    def test_status_normalization_and_validation(self) -> None:
        check = DoctorCheck(
            name="python_runtime",
            category="runtime",
            status="  OK ",
            summary="Python OK",
            detail={"version": "3.12"},
        )
        self.assertEqual(check.status, "ok")
        self.assertEqual(check.to_dict()["status"], "ok")

        with self.assertRaises(ValueError):
            DoctorCheck(
                name="bad",
                category="runtime",
                status="unknown",
                summary="invalid",
            )

    def test_report_counts_and_overall_status(self) -> None:
        ok_report = DoctorReport(
            generated_at="2026-12-31T00:00:00+00:00",
            python_version="3.12.12",
            platform="test",
            checks=(
                DoctorCheck("a", "runtime", "ok", "good"),
                DoctorCheck("b", "detection", "skip", "optional"),
            ),
        )
        self.assertEqual(ok_report.overall_status, "ok")
        self.assertFalse(ok_report.has_errors)
        self.assertEqual(ok_report.ok_count, 1)
        self.assertEqual(ok_report.skip_count, 1)

        warn_report = DoctorReport(
            generated_at="2026-12-31T00:00:00+00:00",
            python_version="3.12.12",
            platform="test",
            checks=(DoctorCheck("a", "artifacts", "warn", "missing root"),),
        )
        self.assertEqual(warn_report.overall_status, "warn")
        self.assertFalse(warn_report.has_errors)

        err_report = DoctorReport(
            generated_at="2026-12-31T00:00:00+00:00",
            python_version="3.12.12",
            platform="test",
            checks=(
                DoctorCheck("a", "artifacts", "warn", "missing root"),
                DoctorCheck("b", "configs", "error", "broken yaml"),
            ),
        )
        self.assertEqual(err_report.overall_status, "error")
        self.assertTrue(err_report.has_errors)
        payload = err_report.to_dict()
        self.assertEqual(payload["counts"]["total"], 2)
        self.assertEqual(payload["counts"]["error"], 1)
        self.assertEqual(payload["counts"]["warn"], 1)


class TestDoctorChecks(unittest.TestCase):
    """Tests for individual doctor diagnostic checks."""

    def test_runtime_and_core_dependencies(self) -> None:
        self.assertEqual(check_python_runtime((3, 12)).status, "ok")
        self.assertEqual(check_python_runtime((99, 0)).status, "error")

        deps = check_core_dependencies()
        self.assertEqual(len(deps), 4)
        self.assertTrue(all(c.status == "ok" for c in deps))

    def test_configs_directory_valid_and_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = check_configs_directory(root / "does_not_exist")
            self.assertEqual(missing[0].status, "warn")

            empty_dir = root / "empty"
            empty_dir.mkdir()
            empty = check_configs_directory(empty_dir)
            self.assertEqual(empty[0].status, "warn")

            cfg_dir = root / "configs"
            cfg_dir.mkdir()
            (cfg_dir / "regression_policy.yaml").write_text(
                "max_tracks_drop_pct: 25.0\n",
                encoding="utf-8",
            )
            (cfg_dir / "alert_policy.yaml").write_text(
                "policy_id: [\n",
                encoding="utf-8",
            )
            results = {c.name: c for c in check_configs_directory(cfg_dir)}
            self.assertEqual(results["config:regression_policy.yaml"].status, "ok")
            self.assertEqual(results["config:alert_policy.yaml"].status, "error")

    def test_artifact_roots_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs = root / "runs"
            (runs / "run_a").mkdir(parents=True)
            (runs / "run_b").mkdir(parents=True)
            regular_file = root / "not_a_dir.txt"
            regular_file.write_text("hi", encoding="utf-8")

            results = check_artifact_roots([runs, root / "missing", regular_file])
            self.assertEqual(results[0].status, "ok")
            self.assertEqual(results[0].detail["subdir_count"], 2)
            self.assertEqual(results[1].status, "warn")
            self.assertEqual(results[2].status, "error")


class TestDoctorReportAndCli(unittest.TestCase):
    """Tests for doctor report renderers, artifact export, and CLI."""

    def test_render_and_write_artifacts(self) -> None:
        report = run_doctor_checks(
            configs_dir=None,
            roots=(),
            generated_at="2026-12-31T00:00:00+00:00",
        )
        text = format_doctor_text(report)
        self.assertIn("event-intelligence doctor", text)
        self.assertIn("python_runtime", text)

        md = generate_doctor_markdown(report)
        self.assertIn("# Event Intelligence Doctor Report", md)
        self.assertIn("`python_runtime`", md)

        with tempfile.TemporaryDirectory() as tmp:
            written = write_doctor_artifacts(report, Path(tmp) / "out")
            self.assertTrue(written["json"].is_file())
            self.assertTrue(written["markdown"].is_file())
            loaded = json.loads(written["json"].read_text(encoding="utf-8"))
            self.assertEqual(loaded["generated_at"], "2026-12-31T00:00:00+00:00")

    def test_cli_json_export_and_fail_on_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_cfg = root / "bad_configs"
            bad_cfg.mkdir()
            (bad_cfg / "retention_policy.yaml").write_text(
                "policy_id: broken\nrules: []\n",
                encoding="utf-8",
            )
            out_dir = root / "doctor_out"

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = doctor_main(
                    [
                        "--configs-dir",
                        str(bad_cfg),
                        "--output-dir",
                        str(out_dir),
                        "--json",
                        "--fail-on-error",
                    ]
                )
            payload = json.loads(buf.getvalue())
            self.assertIn("artifacts", payload)
            self.assertTrue((out_dir / "doctor.json").is_file())
            self.assertTrue((out_dir / "doctor.md").is_file())
            self.assertIn(rc, (0, 2))
            if payload["has_errors"]:
                self.assertEqual(rc, 2)

            bad_yaml = root / "broken_yaml"
            bad_yaml.mkdir()
            (bad_yaml / "scene_bad.yaml").write_text("zones: [\n", encoding="utf-8")
            buf_fail = io.StringIO()
            with redirect_stdout(buf_fail):
                rc_fail = doctor_main(
                    [
                        "--configs-dir",
                        str(bad_yaml),
                        "--json",
                        "--fail-on-error",
                    ]
                )
            self.assertEqual(rc_fail, 2)
            fail_payload = json.loads(buf_fail.getvalue())
            self.assertTrue(fail_payload["has_errors"])
