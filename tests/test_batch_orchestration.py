"""Unit and CLI integration tests for Phase 11q manifest-driven batch orchestration."""

from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from helpers import make_video

from event_intelligence.__main__ import main as cli_main
from event_intelligence.batch import (
    BatchJobSpec,
    BatchManifest,
    load_batch_manifest,
    run_batch_manifest,
    save_batch_manifest,
)
from event_intelligence.compare import RegressionPolicy, save_regression_policy
from event_intelligence.multicam import (
    CameraTopology,
    CameraTransitionRule,
    save_camera_topology,
)
from event_intelligence.pipeline import PipelineConfig, save_pipeline_config
from event_intelligence.spatial import SceneConfig, ZoneSpec, save_scene_config
from event_intelligence.tracking import FrameTracks, TrackDetection, write_tracks_csv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestBatchOrchestration(unittest.TestCase):
    """Tests for BatchManifest YAML I/O, dry-run, failure isolation, regression gates, and CLI."""

    def test_manifest_yaml_roundtrip_and_repo_example(self) -> None:
        manifest = BatchManifest(
            name="nightly_sweep",
            description="Test sweep",
            output_root="outputs/batches/nightly",
            policy_path="configs/regression_policy.yaml",
            fail_on_regression=True,
            run_trends=True,
            z_score_threshold=2.0,
            jobs=(
                BatchJobSpec(
                    run_id="job_1",
                    videos=("v1.mp4",),
                    max_frames=30,
                ),
                BatchJobSpec(
                    run_id="job_2",
                    videos=("v1.mp4", "v2.mp4"),
                    cameras=("cam_a", "cam_b"),
                    validate_topology=True,
                    auto_calibrate_clocks=True,
                    baseline_run_id="job_1",
                ),
            ),
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = save_batch_manifest(manifest, Path(tmp) / "manifest.yaml")
            loaded = load_batch_manifest(path)
        self.assertEqual(loaded.name, "nightly_sweep")
        self.assertTrue(loaded.fail_on_regression)
        self.assertEqual(len(loaded.jobs), 2)
        self.assertTrue(loaded.jobs[1].is_multi_camera)
        self.assertEqual(loaded.jobs[1].cameras, ("cam_a", "cam_b"))

        repo_manifest = load_batch_manifest(
            PROJECT_ROOT / "configs" / "batch_manifest.yaml"
        )
        self.assertEqual(repo_manifest.name, "default_surveillance_sweep")
        self.assertGreaterEqual(len(repo_manifest.jobs), 2)

        with self.assertRaises(ValueError):
            BatchManifest(
                name="dup",
                jobs=(
                    BatchJobSpec(run_id="same", videos=("a.mp4",)),
                    BatchJobSpec(run_id="same", videos=("b.mp4",)),
                ),
            )
        with self.assertRaises(ValueError):
            BatchJobSpec(
                run_id="bad_cams", videos=("a.mp4", "b.mp4"), cameras=("only_one",)
            )

    def test_dry_run_validates_sources_without_executing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            v1 = make_video(root, name="ok.avi", count=4)
            manifest = BatchManifest(
                name="dry_check",
                output_root=str(root / "batch_out"),
                jobs=(
                    BatchJobSpec(run_id="ok_job", videos=(str(v1),)),
                    BatchJobSpec(
                        run_id="missing_job", videos=(str(root / "nope.avi"),)
                    ),
                    BatchJobSpec(run_id="off_job", videos=(str(v1),), enabled=False),
                ),
            )
            report = run_batch_manifest(manifest, project_root=root, dry_run=True)
            self.assertEqual(report.total_jobs, 3)
            self.assertEqual(report.skipped_count, 2)
            self.assertEqual(report.failed_count, 1)
            self.assertFalse(report.all_passed)
            self.assertTrue((root / "batch_out" / "batch_report.json").is_file())
            self.assertTrue((root / "batch_out" / "batch_report.md").is_file())
            self.assertTrue((root / "batch_out" / "batch_outcomes.csv").is_file())

    def test_batch_executes_jobs_isolates_failure_gates_regression_and_aggregates_trends(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            v1 = make_video(root, name="v1.avi", count=6)
            v2 = make_video(root, name="v2.avi", count=6)
            scene_yaml = root / "scene.yaml"
            save_scene_config(
                scene_yaml,
                SceneConfig(
                    zones=[ZoneSpec("plaza", [(0, 0), (64, 0), (64, 48), (0, 48)])],
                    lines=[],
                ),
            )
            good_tracks = root / "good_tracks.csv"
            write_tracks_csv(
                good_tracks,
                [
                    FrameTracks(f, [TrackDetection(f, 1, 10.0, 10.0, 30.0, 30.0, 0.9)])
                    for f in range(6)
                ],
            )
            empty_tracks = root / "empty_tracks.csv"
            write_tracks_csv(empty_tracks, [FrameTracks(f, []) for f in range(6)])

            cfg_good = save_pipeline_config(
                PipelineConfig(
                    precomputed_tracks_csv=str(good_tracks),
                    scene_config_path=str(scene_yaml),
                    save_annotated_video=False,
                    min_dwell_seconds=0.1,
                    smoothing_window=1,
                ),
                root / "cfg_good.yaml",
            )
            cfg_empty = save_pipeline_config(
                PipelineConfig(
                    precomputed_tracks_csv=str(empty_tracks),
                    scene_config_path=str(scene_yaml),
                    save_annotated_video=False,
                    min_dwell_seconds=0.1,
                    smoothing_window=1,
                ),
                root / "cfg_empty.yaml",
            )
            topo_path = save_camera_topology(
                CameraTopology(
                    name="batch_topo",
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
            policy_path = save_regression_policy(
                RegressionPolicy(max_tracks_drop_pct=20.0, max_events_drop_pct=20.0),
                root / "policy.yaml",
            )

            manifest = BatchManifest(
                name="full_sweep",
                output_root=str(root / "batch_out"),
                policy_path=str(policy_path),
                run_trends=True,
                jobs=(
                    BatchJobSpec(
                        run_id="base_run",
                        videos=(str(v1),),
                        config_path=str(cfg_good),
                    ),
                    BatchJobSpec(
                        run_id="regressed_run",
                        videos=(str(v1),),
                        config_path=str(cfg_empty),
                        baseline_run_id="base_run",
                    ),
                    BatchJobSpec(
                        run_id="broken_run",
                        videos=(str(root / "missing.avi"),),
                        config_path=str(cfg_good),
                    ),
                    BatchJobSpec(
                        run_id="multicam_run",
                        videos=(str(v1), str(v2)),
                        cameras=("cam_a", "cam_b"),
                        config_path=str(cfg_good),
                        topology_path=str(topo_path),
                        validate_topology=True,
                        auto_calibrate_clocks=True,
                    ),
                ),
            )
            report = run_batch_manifest(manifest, project_root=root)

            self.assertEqual(report.total_jobs, 4)
            self.assertEqual(report.succeeded_count, 2)
            self.assertEqual(report.regressed_count, 1)
            self.assertEqual(report.failed_count, 1)
            self.assertFalse(report.all_passed)
            self.assertIsNotNone(report.trends_report_path)
            self.assertTrue(Path(report.trends_report_path or "").is_file())

            by_id = {o.run_id: o for o in report.outcomes}
            self.assertEqual(by_id["base_run"].status, "succeeded")
            self.assertEqual(by_id["regressed_run"].status, "regressed")
            self.assertFalse(by_id["regressed_run"].regression_passed)
            self.assertEqual(by_id["broken_run"].status, "failed")
            self.assertEqual(by_id["multicam_run"].status, "succeeded")

            with (root / "batch_out" / "batch_outcomes.csv").open(
                "r", encoding="utf-8"
            ) as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 4)

            # CLI exit codes: 2 for regressed with --fail-on-regression, 0 for healthy batch
            reg_manifest_path = save_batch_manifest(
                BatchManifest(
                    name="cli_reg",
                    output_root=str(root / "cli_reg_out"),
                    policy_path=str(policy_path),
                    run_trends=False,
                    jobs=(
                        BatchJobSpec(
                            run_id="b1",
                            videos=(str(v1),),
                            config_path=str(cfg_good),
                        ),
                        BatchJobSpec(
                            run_id="c1",
                            videos=(str(v1),),
                            config_path=str(cfg_empty),
                            baseline_run_id="b1",
                        ),
                    ),
                ),
                root / "cli_reg.yaml",
            )
            buf_reg = io.StringIO()
            with redirect_stdout(buf_reg):
                rc_reg = cli_main(
                    [
                        "batch",
                        "--manifest",
                        str(reg_manifest_path),
                        "--fail-on-regression",
                        "--json",
                    ]
                )
            self.assertEqual(rc_reg, 2)
            reg_payload = json.loads(buf_reg.getvalue())
            self.assertEqual(reg_payload["regressed_count"], 1)

            ok_manifest_path = save_batch_manifest(
                BatchManifest(
                    name="cli_ok",
                    output_root=str(root / "cli_ok_out"),
                    policy_path=str(policy_path),
                    run_trends=False,
                    jobs=(
                        BatchJobSpec(
                            run_id="ok1",
                            videos=(str(v1),),
                            config_path=str(cfg_good),
                        ),
                    ),
                ),
                root / "cli_ok.yaml",
            )
            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = cli_main(["batch", "--manifest", str(ok_manifest_path)])
            self.assertEqual(rc_ok, 0)
            self.assertIn("Batch Orchestration Report", buf_ok.getvalue())


if __name__ == "__main__":
    unittest.main()
