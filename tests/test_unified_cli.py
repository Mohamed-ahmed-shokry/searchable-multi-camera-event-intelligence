"""Unit and integration tests for Phase 11o unified CLI and pipeline preflight calibration."""

from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path

from helpers import make_video

from event_intelligence.__main__ import main as cli_main
from event_intelligence.multicam import (
    CameraTopology,
    CameraTransitionRule,
    save_camera_topology,
)
from event_intelligence.pipeline import PipelineConfig, run_multi_camera_pipeline
from event_intelligence.spatial import SceneConfig, ZoneSpec, save_scene_config
from event_intelligence.storage.search_events import SCHEMA_DDL
from event_intelligence.tracking import FrameTracks, TrackDetection, write_tracks_csv


class TestUnifiedCliDispatcher(unittest.TestCase):
    """Tests for top-level ``python -m event_intelligence`` subcommand dispatch."""

    def test_help_and_version(self) -> None:
        buf_help = io.StringIO()
        with redirect_stdout(buf_help):
            rc = cli_main(["--help"])
        self.assertEqual(rc, 0)
        out = buf_help.getvalue()
        for sub in (
            "pipeline",
            "search",
            "multicam",
            "compare",
            "evaluate",
            "batch",
            "catalog",
            "alerts",
            "cases",
            "retention",
            "digest",
            "doctor",
            "replay",
        ):
            self.assertIn(sub, out)

        buf_empty = io.StringIO()
        with redirect_stdout(buf_empty):
            rc_empty = cli_main([])
        self.assertEqual(rc_empty, 0)
        self.assertIn("subcommands:", buf_empty.getvalue())

        buf_ver = io.StringIO()
        with redirect_stdout(buf_ver):
            rc_ver = cli_main(["--version"])
        self.assertEqual(rc_ver, 0)
        self.assertIn("event-intelligence ", buf_ver.getvalue())

    def test_unknown_subcommand_returns_exit_2(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli_main(["does-not-exist"])
        self.assertEqual(rc, 2)
        self.assertIn("unknown subcommand", err.getvalue())

    def test_all_subcommands_accept_help(self) -> None:
        for sub in (
            "pipeline",
            "search",
            "multicam",
            "compare",
            "evaluate",
            "evaluation",
            "batch",
            "catalog",
            "alerts",
            "cases",
            "retention",
            "digest",
            "doctor",
            "replay",
        ):
            with self.subTest(subcommand=sub):
                buf = io.StringIO()
                with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                    cli_main([sub, "--help"])
                self.assertEqual(ctx.exception.code, 0)
                self.assertIn("usage:", buf.getvalue())

    def test_live_dispatch_search_and_multicam(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "intelligence.db"
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.executescript(SCHEMA_DDL)
                conn.executemany(
                    "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [
                        ("cam_a", "a.mp4", 10.0, 640, 480, 100, ""),
                        ("cam_b", "b.mp4", 10.0, 640, 480, 100, ""),
                    ],
                )
                conn.commit()

            buf_search = io.StringIO()
            with redirect_stdout(buf_search):
                rc_search = cli_main(
                    ["search", "--db", str(db_path), "--cameras", "--json"]
                )
            self.assertEqual(rc_search, 0)
            cams = json.loads(buf_search.getvalue())
            self.assertEqual([c["camera_id"] for c in cams], ["cam_a", "cam_b"])

            topo_path = save_camera_topology(
                CameraTopology(
                    name="cli_test_topo",
                    transitions=(
                        CameraTransitionRule(
                            from_camera="cam_a",
                            to_camera="cam_b",
                            min_transit_seconds=0.0,
                            max_transit_seconds=10.0,
                        ),
                    ),
                ),
                root / "topo.yaml",
            )
            buf_mc = io.StringIO()
            with redirect_stdout(buf_mc):
                rc_mc = cli_main(
                    [
                        "multicam",
                        "--db",
                        str(db_path),
                        "--topology",
                        str(topo_path),
                        "--validate-topology",
                        "--json",
                    ]
                )
            self.assertEqual(rc_mc, 0)
            val_data = json.loads(buf_mc.getvalue())
            self.assertTrue(val_data["valid"])


class TestMultiCameraPipelinePreflight(unittest.TestCase):
    """Tests for run_multi_camera_pipeline topology validation and auto clock calibration."""

    def test_pipeline_validate_topology_and_auto_calibrate_clocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            v1 = make_video(root, name="c1.avi", count=6)
            v2 = make_video(root, name="c2.avi", count=6)
            scene_yaml = root / "scene.yaml"
            save_scene_config(
                scene_yaml,
                SceneConfig(
                    zones=[ZoneSpec("plaza", [(0, 0), (64, 0), (64, 48), (0, 48)])],
                    lines=[],
                ),
            )
            t1 = root / "t1.csv"
            t2 = root / "t2.csv"
            for path_t in (t1, t2):
                write_tracks_csv(
                    path_t,
                    [
                        FrameTracks(
                            f, [TrackDetection(f, 1, 10.0, 10.0, 30.0, 30.0, 0.9)]
                        )
                        for f in range(6)
                    ],
                )
            cfg = PipelineConfig(
                precomputed_tracks_csv=str(t1),
                scene_config_path=str(scene_yaml),
                save_annotated_video=False,
                min_dwell_seconds=0.1,
                smoothing_window=1,
            )

            valid_topo = save_camera_topology(
                CameraTopology(
                    name="preflight_ok",
                    transitions=(
                        CameraTransitionRule(
                            from_camera="cam_a",
                            to_camera="cam_b",
                            min_transit_seconds=0.0,
                            max_transit_seconds=10.0,
                        ),
                    ),
                ),
                root / "valid_topo.yaml",
            )
            res = run_multi_camera_pipeline(
                [v1, v2],
                cfg,
                camera_ids=["cam_a", "cam_b"],
                output_root=root / "runs",
                run_id="preflight_pass",
                project_root=root,
                precomputed_tracks_by_camera={"cam_a": t1, "cam_b": t2},
                topology_path=valid_topo,
                validate_topology=True,
                auto_calibrate_clocks=True,
            )
            self.assertTrue(res.topology_valid)
            self.assertIn("cam_a", res.calibrated_clock_offsets)
            self.assertIn("cam_b", res.calibrated_clock_offsets)
            mc_dir = Path(res.run_dir) / "multicam"
            self.assertTrue((mc_dir / "topology_validation.json").is_file())
            self.assertTrue((mc_dir / "clock_calibration.json").is_file())
            self.assertTrue((mc_dir / "calibrated_topology.yaml").is_file())

            # Invalid topology fails fast with ValueError when validate_topology=True
            bad_topo = save_camera_topology(
                CameraTopology(
                    name="preflight_bad",
                    transitions=(
                        CameraTransitionRule(
                            from_camera="cam_a",
                            to_camera="cam_missing",
                            min_transit_seconds=0.0,
                            max_transit_seconds=10.0,
                        ),
                    ),
                ),
                root / "bad_topo.yaml",
            )
            with self.assertRaises(ValueError) as ctx:
                run_multi_camera_pipeline(
                    [v1, v2],
                    cfg,
                    camera_ids=["cam_a", "cam_b"],
                    output_root=root / "runs",
                    run_id="preflight_fail",
                    project_root=root,
                    precomputed_tracks_by_camera={"cam_a": t1, "cam_b": t2},
                    topology_path=bad_topo,
                    validate_topology=True,
                )
            self.assertIn("unknown_camera", str(ctx.exception))
            bad_val_json = (
                root
                / "runs"
                / "preflight_fail"
                / "multicam"
                / "topology_validation.json"
            )
            self.assertTrue(bad_val_json.is_file())
            self.assertFalse(
                json.loads(bad_val_json.read_text(encoding="utf-8"))["valid"]
            )


if __name__ == "__main__":
    unittest.main()
