"""Unit and CLI integration tests for Phase 11r multi-run catalog, federated search, and audit."""

from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path

from event_intelligence.__main__ import main as cli_main
from event_intelligence.catalog import (
    audit_catalog,
    build_catalog_index,
    discover_run_dirs,
    inspect_run_entry,
    search_catalog_events,
    search_catalog_insights,
    search_catalog_journeys,
    write_catalog_audit_artifacts,
    write_catalog_index_artifacts,
)
from event_intelligence.storage.search_events import SCHEMA_DDL


def _create_sample_run(
    run_dir: Path,
    *,
    cameras: list[str] | None = None,
    events: list[tuple] | None = None,
    insights: list[tuple] | None = None,
    journeys: list[tuple] | None = None,
    write_metadata: bool = True,
    create_evidence_files: bool = True,
) -> Path:
    """Create a synthetic pipeline run directory with a valid intelligence.db."""
    run_dir.mkdir(parents=True, exist_ok=True)
    if write_metadata:
        (run_dir / "run_config.yaml").write_text("model: yolo11m\n", encoding="utf-8")
        (run_dir / "analytics_summary.json").write_text(
            json.dumps({"total_events": len(events or [])}),
            encoding="utf-8",
        )
        (run_dir / "intelligence_report.md").write_text("# Report\n", encoding="utf-8")

    db_path = run_dir / "intelligence.db"
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.executescript(SCHEMA_DDL)
        for cam in cameras or ["cam_a"]:
            conn.execute(
                "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
                (cam, f"{cam}.mp4", 10.0, 640, 480, 100, "2026-12-05T00:00:00Z"),
            )
            conn.execute(
                "INSERT INTO tracks VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (1, cam, 0, 50, 51, 5.1, 51, 120.0),
            )

        for ev in events or []:
            conn.execute(
                "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ev,
            )
            if create_evidence_files:
                for raw_path in ev[8:12]:
                    if raw_path:
                        target = run_dir / raw_path
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(b"fake-media-bytes")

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


class TestCatalogDiscoveryAndIndex(unittest.TestCase):
    """Tests for run discovery, indexing, and corrupt/partial DB isolation."""

    def test_discover_flat_and_nested_deduplicated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_a = _create_sample_run(root / "runs" / "run_alpha")
            run_b = _create_sample_run(root / "batches" / "nightly" / "run_beta")

            found = discover_run_dirs([root / "runs", root / "batches", run_a])
            self.assertEqual(found, [run_a.resolve(), run_b.resolve()])

            non_rec = discover_run_dirs([root / "batches"], recursive=False)
            self.assertEqual(non_rec, [])

    def test_build_catalog_index_and_corrupt_db_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_sample_run(
                root / "run_good",
                cameras=["entrance", "concourse"],
                events=[
                    (
                        "evt_0001",
                        "entrance",
                        "dwell_time_event",
                        1,
                        "lobby",
                        1.0,
                        6.0,
                        5.0,
                        "snapshots/evt_0001_1.jpg",
                        "crops/evt_0001_1.jpg",
                        "clips/evt_0001_1.mp4",
                        "",
                    )
                ],
                insights=[
                    (
                        "ins_0001",
                        "entrance",
                        "loitering",
                        "high",
                        1,
                        "lobby",
                        1.0,
                        6.0,
                        5.0,
                        "Extended dwell in lobby",
                        "",
                        "",
                        "",
                        "",
                        "{}",
                    )
                ],
                journeys=[
                    (
                        "jr_0001",
                        "site_a",
                        2,
                        json.dumps(["entrance", "concourse"]),
                        1.0,
                        12.0,
                        11.0,
                        0.91,
                        "[]",
                    )
                ],
            )
            bad_dir = root / "run_corrupt"
            bad_dir.mkdir(parents=True)
            (bad_dir / "intelligence.db").write_text(
                "not a valid sqlite database", encoding="utf-8"
            )

            index = build_catalog_index(root)
            self.assertEqual(index.total_runs, 2)
            self.assertEqual(index.healthy_runs, 1)
            self.assertEqual(index.unhealthy_runs, 1)
            self.assertEqual(index.total_events, 1)
            self.assertEqual(index.total_tracks, 2)
            self.assertEqual(index.total_insights, 1)
            self.assertEqual(index.total_journeys, 1)
            self.assertEqual(index.total_clips, 1)

            good_entry = next(r for r in index.runs if r.run_id == "run_good")
            self.assertTrue(good_entry.schema_ok)
            self.assertEqual(good_entry.camera_ids, ("concourse", "entrance"))
            self.assertTrue(good_entry.has_config)
            self.assertTrue(good_entry.has_analytics)
            self.assertTrue(good_entry.has_report)

            bad_entry = next(r for r in index.runs if r.run_id == "run_corrupt")
            self.assertFalse(bad_entry.schema_ok)
            self.assertIsNotNone(bad_entry.error)

    def test_inspect_run_entry_missing_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entry = inspect_run_entry(Path(tmp) / "empty_run")
            self.assertFalse(entry.schema_ok)
            self.assertEqual(entry.error, "Missing intelligence.db")


class TestCatalogFederatedSearch(unittest.TestCase):
    """Tests for federated cross-run event, insight, and journey queries."""

    def test_federated_events_insights_and_journeys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_sample_run(
                root / "run_01",
                cameras=["entrance"],
                events=[
                    (
                        "evt_0001",
                        "entrance",
                        "dwell_time_event",
                        1,
                        "lobby",
                        2.0,
                        8.0,
                        6.0,
                        "snapshots/evt_0001_1.jpg",
                        "crops/evt_0001_1.jpg",
                        "clips/evt_0001_1.mp4",
                        "",
                    ),
                    (
                        "evt_0002",
                        "entrance",
                        "zone_entry",
                        2,
                        "aisle",
                        1.0,
                        1.0,
                        0.0,
                        "snapshots/evt_0002_2.jpg",
                        "crops/evt_0002_2.jpg",
                        "",
                        "",
                    ),
                ],
                insights=[
                    (
                        "ins_0001",
                        "entrance",
                        "crowding",
                        "high",
                        None,
                        "lobby",
                        3.0,
                        9.0,
                        6.0,
                        "Lobby crowding",
                        "",
                        "",
                        "",
                        "",
                        "{}",
                    )
                ],
                journeys=[
                    (
                        "jr_0001",
                        "site_a",
                        2,
                        json.dumps(["entrance", "concourse"]),
                        2.0,
                        10.0,
                        8.0,
                        0.85,
                        "[]",
                    )
                ],
            )
            _create_sample_run(
                root / "run_02",
                cameras=["concourse"],
                events=[
                    (
                        "evt_0001",
                        "concourse",
                        "dwell_time_event",
                        3,
                        "lobby",
                        0.5,
                        4.5,
                        4.0,
                        "snapshots/evt_0001_3.jpg",
                        "crops/evt_0001_3.jpg",
                        "",
                        "",
                    )
                ],
                insights=[
                    (
                        "ins_0002",
                        "concourse",
                        "loitering",
                        "low",
                        3,
                        "lobby",
                        0.5,
                        4.5,
                        4.0,
                        "Short dwell",
                        "",
                        "",
                        "",
                        "",
                        "{}",
                    )
                ],
                journeys=[
                    (
                        "jr_0002",
                        "site_a",
                        3,
                        json.dumps(["entrance", "concourse", "exit"]),
                        1.0,
                        15.0,
                        14.0,
                        0.95,
                        "[]",
                    )
                ],
            )

            # Federated event query across both runs ordered by start_time
            ev_rep = search_catalog_events(
                root, event_type="dwell_time_event", zone_id="lobby"
            )
            self.assertEqual(ev_rep.scanned_runs, 2)
            self.assertEqual(ev_rep.matched_runs, 2)
            self.assertEqual(ev_rep.total_hits, 2)
            self.assertEqual(
                [(h.run_id, h.event_id) for h in ev_rep.events],
                [("run_02", "evt_0001"), ("run_01", "evt_0001")],
            )
            self.assertTrue(Path(ev_rep.events[1].resolved_clip_path).is_file())

            # Clip filter + min_duration
            clip_rep = search_catalog_events(root, has_clip=True, min_duration=5.0)
            self.assertEqual(clip_rep.total_hits, 1)
            self.assertEqual(clip_rep.events[0].run_id, "run_01")

            # Insights filtered by severity
            ins_rep = search_catalog_insights(root, severity="HIGH")
            self.assertEqual(ins_rep.total_hits, 1)
            self.assertEqual(ins_rep.insights[0].insight_type, "crowding")

            # Journeys filtered by camera & min_hops + limit
            jr_rep = search_catalog_journeys(root, camera_id="exit", min_hops=3)
            self.assertEqual(jr_rep.total_hits, 1)
            self.assertEqual(jr_rep.journeys[0].run_id, "run_02")

            jr_lim = search_catalog_journeys(root, limit=1)
            self.assertEqual(jr_lim.total_hits, 1)
            self.assertEqual(jr_lim.journeys[0].journey_id, "jr_0002")


class TestCatalogAuditAndReports(unittest.TestCase):
    """Tests for cross-run evidence integrity auditing and artifact exports."""

    def test_audit_pass_warn_fail_and_artifact_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1. Clean run -> pass
            _create_sample_run(
                root / "run_pass",
                events=[
                    (
                        "evt_0001",
                        "cam_a",
                        "dwell_time_event",
                        1,
                        "z1",
                        1.0,
                        4.0,
                        3.0,
                        "snapshots/evt_0001_1.jpg",
                        "crops/evt_0001_1.jpg",
                        "",
                        "",
                    )
                ],
                write_metadata=True,
                create_evidence_files=True,
            )
            # 2. Missing run_config.yaml & analytics_summary.json -> warn
            _create_sample_run(
                root / "run_warn",
                events=[],
                write_metadata=False,
            )
            # 3. Missing snapshot + empty crop + negative duration -> fail
            fail_dir = _create_sample_run(
                root / "run_fail",
                events=[
                    (
                        "evt_0099",
                        "cam_a",
                        "dwell_time_event",
                        1,
                        "z1",
                        5.0,
                        2.0,
                        -3.0,
                        "snapshots/missing.jpg",
                        "crops/empty.jpg",
                        "",
                        "",
                    )
                ],
                write_metadata=True,
                create_evidence_files=False,
            )
            empty_crop = fail_dir / "crops" / "empty.jpg"
            empty_crop.parent.mkdir(parents=True, exist_ok=True)
            empty_crop.write_bytes(b"")

            audit = audit_catalog(root)
            self.assertEqual(audit.total_runs, 3)
            self.assertEqual(audit.passed_runs, 1)
            self.assertEqual(audit.warned_runs, 1)
            self.assertEqual(audit.failed_runs, 1)
            self.assertFalse(audit.all_passed)
            self.assertEqual(audit.total_checked_evidence, 4)
            self.assertEqual(audit.total_missing_evidence, 1)
            self.assertEqual(audit.total_empty_evidence, 1)

            # Export index and audit artifacts
            out_dir = root / "exports"
            idx_paths = write_catalog_index_artifacts(
                build_catalog_index(root), out_dir
            )
            aud_paths = write_catalog_audit_artifacts(audit, out_dir)
            for p in (*idx_paths.values(), *aud_paths.values()):
                self.assertTrue(p.is_file(), f"Expected exported artifact: {p}")
                self.assertGreater(p.stat().st_size, 0)


class TestCatalogCli(unittest.TestCase):
    """CLI integration tests for ``event-intelligence catalog``."""

    def test_cli_index_search_and_audit_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_sample_run(
                root / "run_ok",
                cameras=["cam_a"],
                events=[
                    (
                        "evt_0001",
                        "cam_a",
                        "dwell_time_event",
                        1,
                        "lobby",
                        1.0,
                        5.0,
                        4.0,
                        "snapshots/evt_0001_1.jpg",
                        "crops/evt_0001_1.jpg",
                        "",
                        "",
                    )
                ],
                insights=[
                    (
                        "ins_0001",
                        "cam_a",
                        "loitering",
                        "medium",
                        1,
                        "lobby",
                        1.0,
                        5.0,
                        4.0,
                        "Dwell alert",
                        "",
                        "",
                        "",
                        "",
                        "{}",
                    )
                ],
                journeys=[
                    (
                        "jr_0001",
                        "site",
                        2,
                        json.dumps(["cam_a", "cam_b"]),
                        1.0,
                        9.0,
                        8.0,
                        0.9,
                        "[]",
                    )
                ],
            )
            _create_sample_run(
                root / "run_broken_evidence",
                cameras=["cam_a"],
                events=[
                    (
                        "evt_0002",
                        "cam_a",
                        "zone_entry",
                        2,
                        "lobby",
                        2.0,
                        2.0,
                        0.0,
                        "snapshots/missing.jpg",
                        "",
                        "",
                        "",
                    )
                ],
                create_evidence_files=False,
            )

            # 1. Index --json + --output-dir
            out_dir = root / "out"
            buf_idx = io.StringIO()
            with redirect_stdout(buf_idx):
                rc_idx = cli_main(
                    [
                        "catalog",
                        "--roots",
                        str(root),
                        "--output-dir",
                        str(out_dir),
                        "--json",
                    ]
                )
            self.assertEqual(rc_idx, 0)
            idx_payload = json.loads(buf_idx.getvalue())
            self.assertEqual(idx_payload["total_runs"], 2)
            self.assertTrue((out_dir / "catalog_index.json").is_file())
            self.assertTrue((out_dir / "catalog_runs.csv").is_file())
            self.assertTrue((out_dir / "catalog_report.md").is_file())

            # 2. --search-events --json
            buf_ev = io.StringIO()
            with redirect_stdout(buf_ev):
                rc_ev = cli_main(
                    [
                        "catalog",
                        "--roots",
                        str(root),
                        "--search-events",
                        "--event-type",
                        "dwell_time_event",
                        "--json",
                    ]
                )
            self.assertEqual(rc_ev, 0)
            self.assertEqual(json.loads(buf_ev.getvalue())["total_hits"], 1)

            # 3. --search-insights Markdown
            buf_ins = io.StringIO()
            with redirect_stdout(buf_ins):
                rc_ins = cli_main(
                    [
                        "catalog",
                        "--roots",
                        str(root),
                        "--search-insights",
                        "--severity",
                        "medium",
                    ]
                )
            self.assertEqual(rc_ins, 0)
            self.assertIn("Federated Search Report (insights)", buf_ins.getvalue())

            # 4. --search-journeys --json
            buf_jr = io.StringIO()
            with redirect_stdout(buf_jr):
                rc_jr = cli_main(
                    [
                        "catalog",
                        "--roots",
                        str(root),
                        "--search-journeys",
                        "--min-hops",
                        "2",
                        "--json",
                    ]
                )
            self.assertEqual(rc_jr, 0)
            self.assertEqual(json.loads(buf_jr.getvalue())["total_hits"], 1)

            # 5. --audit --fail-on-issues returns exit 2 when run_broken_evidence fails
            buf_aud = io.StringIO()
            with redirect_stdout(buf_aud):
                rc_aud = cli_main(
                    [
                        "catalog",
                        "--roots",
                        str(root),
                        "--audit",
                        "--fail-on-issues",
                        "--output-dir",
                        str(out_dir),
                        "--json",
                    ]
                )
            self.assertEqual(rc_aud, 2)
            aud_payload = json.loads(buf_aud.getvalue())
            self.assertEqual(aud_payload["failed_runs"], 1)
            self.assertTrue((out_dir / "catalog_audit.json").is_file())
            self.assertTrue((out_dir / "catalog_audit_findings.csv").is_file())
            self.assertTrue((out_dir / "catalog_audit_report.md").is_file())

            # 6. --audit --run-id run_ok --fail-on-issues returns exit 0
            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = cli_main(
                    [
                        "catalog",
                        "--roots",
                        str(root),
                        "--audit",
                        "--run-id",
                        "run_ok",
                        "--fail-on-issues",
                    ]
                )
            self.assertEqual(rc_ok, 0)
            self.assertIn("PASS", buf_ok.getvalue())

    def test_multicam_layout_skips_camera_subdirs_and_resolves_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mc_dir = _create_sample_run(
                root / "mc_run",
                cameras=["cam_entrance", "cam_aisle"],
                events=[
                    (
                        "evt_0001",
                        "cam_entrance",
                        "dwell_time_event",
                        1,
                        "lobby",
                        1.0,
                        4.0,
                        3.0,
                        "snapshots/evt_0001_1.jpg",
                        "crops/evt_0001_1.jpg",
                        "",
                        "",
                    )
                ],
                write_metadata=False,
                create_evidence_files=False,
            )
            (mc_dir / "run_config.yaml").write_text(
                "model: yolo11m\n", encoding="utf-8"
            )
            # Per-camera child run directory with its own intelligence.db & evidence
            cam_dir = _create_sample_run(
                mc_dir / "cameras" / "cam_entrance",
                cameras=["cam_entrance"],
                events=[
                    (
                        "evt_0001",
                        "cam_entrance",
                        "dwell_time_event",
                        1,
                        "lobby",
                        1.0,
                        4.0,
                        3.0,
                        "snapshots/evt_0001_1.jpg",
                        "crops/evt_0001_1.jpg",
                        "",
                        "",
                    )
                ],
                write_metadata=True,
                create_evidence_files=True,
            )
            self.assertTrue((cam_dir / "intelligence.db").is_file())

            # Discovery should find only mc_run, not cameras/cam_entrance
            discovered = discover_run_dirs(root)
            self.assertEqual(discovered, [mc_dir.resolve()])

            # Audit should pass with both snapshot & crop resolved under cameras/cam_entrance/
            audit = audit_catalog(root)
            self.assertEqual(audit.total_runs, 1)
            self.assertTrue(audit.all_passed)
            self.assertEqual(audit.passed_runs, 1)
            self.assertEqual(audit.total_checked_evidence, 2)
            self.assertEqual(audit.total_missing_evidence, 0)

            # Federated search resolves snapshot path under cameras/cam_entrance/
            ev = search_catalog_events(root, camera_id="cam_entrance")
            self.assertEqual(ev.total_hits, 1)
            self.assertTrue(Path(ev.events[0].resolved_snapshot_path).is_file())
