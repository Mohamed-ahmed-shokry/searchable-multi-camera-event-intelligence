"""Unit and CLI integration tests for Phase 11t forensic cases and visual redaction."""

from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path

import cv2
import numpy as np

from event_intelligence.__main__ import main as cli_main
from event_intelligence.alerts import (
    AlertEvaluationReport,
    AlertRecord,
    write_alert_artifacts,
)
from event_intelligence.cases import (
    BoundingBox,
    RedactionConfig,
    build_case_package,
    clamp_box,
    compute_file_sha256,
    load_alert_report_from_json,
    lookup_snapshot_boxes,
    redact_image_regions,
    redact_snapshot_file,
    verify_case_package,
)
from event_intelligence.storage.search_events import SCHEMA_DDL


def _make_textured_frame(width: int = 200, height: int = 120) -> np.ndarray:
    """Create a deterministic high-contrast BGR checkerboard frame for redaction tests."""
    y_idx, x_idx = np.indices((height, width))
    checker = ((x_idx // 4 + y_idx // 4) % 2).astype(np.uint8)
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:, :, 0] = checker * 240
    frame[:, :, 1] = (1 - checker) * 200
    frame[:, :, 2] = ((x_idx * 3 + y_idx * 5) % 256).astype(np.uint8)
    return frame


class TestRedactionConfigAndOpenCV(unittest.TestCase):
    """Tests for RedactionConfig validation, box clamping, and OpenCV redaction."""

    def test_redaction_config_validation(self) -> None:
        cfg = RedactionConfig(mode="bystanders", method="pixelate", pixel_block_size=8)
        self.assertEqual(cfg.mode, "bystanders")
        self.assertEqual(cfg.method, "pixelate")

        with self.assertRaises(ValueError):
            RedactionConfig(mode="unknown")
        with self.assertRaises(ValueError):
            RedactionConfig(method="mosaic")
        with self.assertRaises(ValueError):
            RedactionConfig(kernel_size=4)
        with self.assertRaises(ValueError):
            RedactionConfig(pixel_block_size=1)
        with self.assertRaises(ValueError):
            RedactionConfig(padding_px=-1)

    def test_clamp_box_bounds_and_invalid(self) -> None:
        box = BoundingBox(track_id=1, x1=-10.2, y1=5.4, x2=250.8, y2=130.1)
        self.assertEqual(
            clamp_box(box, width=200, height=120, padding_px=2), (0, 3, 200, 120)
        )
        empty = BoundingBox(track_id=2, x1=300.0, y1=10.0, x2=350.0, y2=50.0)
        self.assertIsNone(clamp_box(empty, width=200, height=120))

    def test_redact_bystanders_preserves_subject_blur_and_pixelate(self) -> None:
        frame = _make_textured_frame()
        boxes = (
            BoundingBox(track_id=1, x1=10, y1=10, x2=70, y2=90),
            BoundingBox(track_id=2, x1=110, y1=15, x2=180, y2=100),
        )
        for method in ("blur", "pixelate"):
            with self.subTest(method=method):
                cfg = RedactionConfig(
                    mode="bystanders", method=method, kernel_size=15, padding_px=0
                )
                out, redacted_ids = redact_image_regions(
                    frame, boxes, cfg, subject_track_id=1
                )
                self.assertEqual(redacted_ids, (2,))
                # Subject box (track 1) must be pixel-identical to original
                self.assertTrue(np.array_equal(out[10:90, 10:70], frame[10:90, 10:70]))
                # Bystander box (track 2) must be visually altered
                self.assertFalse(
                    np.array_equal(out[15:100, 110:180], frame[15:100, 110:180])
                )

    def test_redact_all_and_none_modes(self) -> None:
        frame = _make_textured_frame()
        boxes = (
            BoundingBox(track_id=1, x1=10, y1=10, x2=70, y2=90),
            BoundingBox(track_id=2, x1=110, y1=15, x2=180, y2=100),
        )
        out_none, ids_none = redact_image_regions(
            frame, boxes, RedactionConfig(mode="none"), subject_track_id=1
        )
        self.assertEqual(ids_none, ())
        self.assertTrue(np.array_equal(out_none, frame))

        out_all, ids_all = redact_image_regions(
            frame,
            boxes,
            RedactionConfig(mode="all", method="blur", kernel_size=15, padding_px=0),
            subject_track_id=1,
        )
        self.assertEqual(ids_all, (1, 2))
        self.assertFalse(np.array_equal(out_all[10:90, 10:70], frame[10:90, 10:70]))
        self.assertFalse(
            np.array_equal(out_all[15:100, 110:180], frame[15:100, 110:180])
        )


def _create_case_test_run(run_dir: Path) -> tuple[Path, Path, Path]:
    """Create a synthetic run with intelligence.db, snapshot JPG, and clip MP4."""
    run_dir.mkdir(parents=True, exist_ok=True)
    snap_dir = run_dir / "snapshots"
    clip_dir = run_dir / "clips"
    snap_dir.mkdir(parents=True, exist_ok=True)
    clip_dir.mkdir(parents=True, exist_ok=True)

    snap_path = snap_dir / "evt_0001_1.jpg"
    cv2.imwrite(str(snap_path), _make_textured_frame())
    clip_path = clip_dir / "evt_0001_1.mp4"
    clip_path.write_bytes(b"synthetic-mp4-evidence-bytes-v1")

    db_path = run_dir / "intelligence.db"
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.executescript(SCHEMA_DDL)
        conn.execute(
            "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("cam_a", "cam_a.mp4", 10.0, 200, 120, 100, "2026-12-10T00:00:00Z"),
        )
        conn.execute(
            "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("cam_b", "cam_b.mp4", 10.0, 200, 120, 100, "2026-12-10T00:00:00Z"),
        )
        # Frame 25 at t=2.5s on cam_a has subject track 1 and bystander track 2
        conn.execute(
            "INSERT INTO trajectories VALUES (?, ?, ?, ?, ?, ?)",
            (1, "cam_a", 25, 2.5, 40.0, 90.0),
        )
        conn.execute(
            "INSERT INTO trajectories VALUES (?, ?, ?, ?, ?, ?)",
            (2, "cam_a", 25, 2.5, 145.0, 100.0),
        )
        conn.execute(
            "INSERT INTO track_observations (camera_id, frame_id, track_id, x1, y1, x2, y2, confidence) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("cam_a", 25, 1, 10.0, 10.0, 70.0, 90.0, 0.92),
        )
        conn.execute(
            "INSERT INTO track_observations (camera_id, frame_id, track_id, x1, y1, x2, y2, confidence) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("cam_a", 25, 2, 110.0, 15.0, 180.0, 100.0, 0.88),
        )
        # Different camera track at same frame should not leak into cam_a lookup
        conn.execute(
            "INSERT INTO track_observations (camera_id, frame_id, track_id, x1, y1, x2, y2, confidence) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("cam_b", 25, 99, 5.0, 5.0, 50.0, 50.0, 0.95),
        )
        conn.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "evt_0001",
                "cam_a",
                "dwell_time_event",
                1,
                "entrance",
                1.0,
                6.0,
                5.0,
                "snapshots/evt_0001_1.jpg",
                "",
                "clips/evt_0001_1.mp4",
                "",
            ),
        )
        conn.commit()
    return db_path, snap_path, clip_path


class TestSnapshotBoxLookupAndFileRedaction(unittest.TestCase):
    """Tests for SQLite bounding-box lookup and non-destructive file redaction."""

    def test_lookup_snapshot_boxes_filters_camera(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path, _, _ = _create_case_test_run(Path(tmp) / "run_01")
            boxes = lookup_snapshot_boxes(
                db_path,
                camera_id="cam_a",
                start_time=1.0,
                end_time=6.0,
                subject_track_id=1,
            )
            self.assertEqual([b.track_id for b in boxes], [1, 2])
            self.assertEqual(lookup_snapshot_boxes(Path(tmp) / "missing.db"), ())

    def test_lookup_snapshot_boxes_legacy_schema_without_camera_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "legacy.db"
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.executescript(
                    """
                    CREATE TABLE trajectories (
                        track_id INTEGER, frame_id INTEGER, timestamp REAL, x REAL, y REAL
                    );
                    CREATE TABLE track_observations (
                        frame_id INTEGER, track_id INTEGER,
                        x1 REAL, y1 REAL, x2 REAL, y2 REAL, confidence REAL
                    );
                    """
                )
                conn.execute("INSERT INTO trajectories VALUES (4, 10, 1.0, 50.0, 80.0)")
                conn.execute(
                    "INSERT INTO track_observations VALUES (10, 4, 10, 10, 60, 80, 0.9)"
                )
                conn.execute(
                    "INSERT INTO track_observations VALUES (10, 7, 100, 15, 160, 95, 0.85)"
                )
                conn.commit()
            boxes = lookup_snapshot_boxes(
                db_path, start_time=0.0, end_time=2.0, subject_track_id=4
            )
            self.assertEqual([b.track_id for b in boxes], [4, 7])

    def test_redact_snapshot_file_leaves_source_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path, snap_path, _ = _create_case_test_run(root / "run_01")
            orig_hash = compute_file_sha256(snap_path)
            boxes = lookup_snapshot_boxes(
                db_path,
                camera_id="cam_a",
                start_time=1.0,
                end_time=6.0,
                subject_track_id=1,
            )
            dst_path = root / "out" / "redacted.jpg"
            applied, redacted_ids = redact_snapshot_file(
                snap_path,
                dst_path,
                boxes,
                RedactionConfig(mode="bystanders", method="blur", kernel_size=15),
                subject_track_id=1,
            )
            self.assertTrue(applied)
            self.assertEqual(redacted_ids, (2,))
            self.assertTrue(dst_path.is_file())
            self.assertEqual(compute_file_sha256(snap_path), orig_hash)
            self.assertNotEqual(compute_file_sha256(dst_path), orig_hash)


class TestCasePackagingAndJsonRoundtrip(unittest.TestCase):
    """Tests for build_case_package and alerts.json round-trip loading."""

    def test_build_case_package_with_bystander_redaction_and_severity_filter(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "run_01"
            _, snap_path, clip_path = _create_case_test_run(run_dir)
            report = AlertEvaluationReport(
                policy_id="pol_01",
                policy_name="Test Policy",
                roots=(root.as_posix(),),
                scanned_runs=1,
                alerts=(
                    AlertRecord(
                        alert_id="alrt_0001",
                        rule_id="r_dwell",
                        rule_name="High Dwell",
                        rule_kind="event",
                        severity="high",
                        run_id="run_01",
                        run_dir=run_dir.as_posix(),
                        camera_id="cam_a",
                        zone_id="entrance",
                        track_id=1,
                        start_time=1.0,
                        end_time=6.0,
                        hit_count=1,
                        summary="Track 1 dwelled 5s in entrance.",
                        source_ids=("evt_0001",),
                        evidence_snapshots=(snap_path.as_posix(),),
                        evidence_clips=(clip_path.as_posix(),),
                    ),
                    AlertRecord(
                        alert_id="alrt_0002",
                        rule_id="r_info",
                        rule_name="Low Info",
                        rule_kind="event",
                        severity="info",
                        run_id="run_01",
                        run_dir=run_dir.as_posix(),
                        camera_id="cam_a",
                        zone_id="entrance",
                        track_id=2,
                        start_time=2.0,
                        end_time=3.0,
                        hit_count=1,
                        summary="Informational event.",
                    ),
                ),
            )

            alerts_out = root / "alerts_out"
            artifacts = write_alert_artifacts(report, alerts_out)
            loaded = load_alert_report_from_json(artifacts["json"])
            self.assertEqual(loaded.total_alerts, 2)
            self.assertEqual(loaded.alerts[0].alert_id, "alrt_0001")

            case_dir = root / "case_01"
            manifest = build_case_package(
                loaded,
                case_dir,
                case_id="case_01",
                title="Entrance Dwell Investigation",
                min_severity="high",
                redaction=RedactionConfig(mode="bystanders", method="pixelate"),
            )
            self.assertEqual(manifest.alert_count, 1)
            self.assertEqual(manifest.redacted_snapshot_count, 1)
            self.assertTrue((case_dir / "case_manifest.json").is_file())
            self.assertTrue((case_dir / "case_dossier.md").is_file())
            self.assertTrue((case_dir / "alerts.csv").is_file())

            dossier = (case_dir / "case_dossier.md").read_text(encoding="utf-8")
            self.assertIn("Entrance Dwell Investigation", dossier)
            self.assertIn("[snapshot [redacted]]", dossier)
            self.assertIn("[clip]", dossier)

            raw_manifest = json.loads(
                (case_dir / "case_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(raw_manifest["schema_version"], 1)
            self.assertEqual(len(raw_manifest["artifacts"]), 4)


class TestCaseChainOfCustodyVerification(unittest.TestCase):
    """Tests for verify_case_package integrity and tamper detection."""

    def test_verify_intact_tampered_and_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "run_01"
            _, snap_path, clip_path = _create_case_test_run(run_dir)
            report = AlertEvaluationReport(
                policy_id="pol_01",
                policy_name="Test Policy",
                roots=(root.as_posix(),),
                scanned_runs=1,
                alerts=(
                    AlertRecord(
                        alert_id="alrt_0001",
                        rule_id="r_dwell",
                        rule_name="High Dwell",
                        rule_kind="event",
                        severity="high",
                        run_id="run_01",
                        run_dir=run_dir.as_posix(),
                        camera_id="cam_a",
                        zone_id="entrance",
                        track_id=1,
                        start_time=1.0,
                        end_time=6.0,
                        hit_count=1,
                        summary="Track 1 dwelled 5s in entrance.",
                        evidence_snapshots=(snap_path.as_posix(),),
                        evidence_clips=(clip_path.as_posix(),),
                    ),
                ),
            )
            case_dir = root / "case_verify"
            manifest = build_case_package(report, case_dir)

            ok = verify_case_package(case_dir)
            self.assertTrue(ok.is_valid)
            self.assertEqual(ok.checked_files, len(manifest.artifacts))
            self.assertEqual(ok.passed_files, len(manifest.artifacts))

            # Tamper with case_dossier.md
            dossier_path = case_dir / "case_dossier.md"
            dossier_path.write_text(
                dossier_path.read_text(encoding="utf-8") + "\nTAMPERED\n",
                encoding="utf-8",
            )
            tampered = verify_case_package(case_dir)
            self.assertFalse(tampered.is_valid)
            codes = {f.code for f in tampered.findings}
            self.assertIn("sha256_mismatch", codes)
            self.assertIn("size_mismatch", codes)

            # Delete alerts.csv
            (case_dir / "alerts.csv").unlink()
            missing = verify_case_package(case_dir)
            self.assertFalse(missing.is_valid)
            self.assertIn("missing_file", {f.code for f in missing.findings})

    def test_verify_missing_or_corrupt_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_dir = Path(tmp) / "empty_case"
            empty_dir.mkdir()
            res_missing = verify_case_package(empty_dir)
            self.assertFalse(res_missing.is_valid)
            self.assertEqual(res_missing.findings[0].code, "manifest_missing")

            (empty_dir / "case_manifest.json").write_text("{bad json", encoding="utf-8")
            res_corrupt = verify_case_package(empty_dir)
            self.assertFalse(res_corrupt.is_valid)
            self.assertEqual(res_corrupt.findings[0].code, "manifest_error")


class TestCasesCliIntegration(unittest.TestCase):
    """CLI integration tests for ``event-intelligence cases``."""

    def test_cli_policy_package_redact_and_verify_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs_root = root / "runs"
            _create_case_test_run(runs_root / "run_01")

            policy_path = root / "policy.yaml"
            policy_path.write_text(
                "policy_id: cli_test\n"
                "name: CLI Case Policy\n"
                "rules:\n"
                "  - rule_id: dwell_high\n"
                "    name: Dwell Alert\n"
                "    kind: event\n"
                "    severity: high\n"
                "    event_type: dwell_time_event\n"
                "    min_duration: 2.0\n",
                encoding="utf-8",
            )

            case_dir = root / "case_cli"
            buf_pkg = io.StringIO()
            with redirect_stdout(buf_pkg):
                rc_pkg = cli_main(
                    [
                        "cases",
                        "--policy",
                        str(policy_path),
                        "--roots",
                        str(runs_root),
                        "--redact",
                        "bystanders",
                        "--redact-method",
                        "blur",
                        "--output-dir",
                        str(case_dir),
                        "--json",
                    ]
                )
            self.assertEqual(rc_pkg, 0)
            pkg_payload = json.loads(buf_pkg.getvalue())
            self.assertEqual(pkg_payload["alert_count"], 1)
            self.assertEqual(pkg_payload["redacted_snapshot_count"], 1)

            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = cli_main(["cases", "--verify", str(case_dir), "--json"])
            self.assertEqual(rc_ok, 0)
            ok_payload = json.loads(buf_ok.getvalue())
            self.assertTrue(ok_payload["is_valid"])

            # Tamper with alerts.csv -> --verify must exit 2
            (case_dir / "alerts.csv").write_text("tampered\n", encoding="utf-8")
            buf_bad = io.StringIO()
            with redirect_stdout(buf_bad):
                rc_bad = cli_main(["cases", "--verify", str(case_dir), "--json"])
            self.assertEqual(rc_bad, 2)
            bad_payload = json.loads(buf_bad.getvalue())
            self.assertFalse(bad_payload["is_valid"])
