"""Manifest-driven batch orchestration engine with regression gating and trend sweeps."""

from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path

import yaml

from event_intelligence.batch.report import write_batch_artifacts
from event_intelligence.batch.types import (
    BatchJobOutcome,
    BatchManifest,
    BatchRunReport,
)
from event_intelligence.compare import (
    RegressionPolicy,
    analyze_multi_run_trends,
    compare_runs,
    load_regression_policy,
    write_trends_artifacts,
)
from event_intelligence.pipeline import (
    PipelineConfig,
    load_pipeline_config,
    run_multi_camera_pipeline,
    run_pipeline,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _resolve_path(raw: Path | str, root: Path) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else (root / p)


def load_batch_manifest(path: Path | str) -> BatchManifest:
    """Load a BatchManifest specification from a YAML file."""
    manifest_path = Path(path)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Batch manifest YAML not found: {manifest_path}")
    raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if raw is None:
        return BatchManifest()
    if not isinstance(raw, dict):
        raise TypeError(
            f"Batch manifest YAML must contain a mapping, got {type(raw).__name__}"
        )
    return BatchManifest.from_dict(raw)


def save_batch_manifest(manifest: BatchManifest, path: Path | str) -> Path:
    """Write a BatchManifest specification to a YAML file."""
    manifest_path = Path(path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        yaml.safe_dump(manifest.to_dict(), sort_keys=False),
        encoding="utf-8",
    )
    return manifest_path


def run_batch_manifest(
    manifest: BatchManifest,
    *,
    output_root: Path | str | None = None,
    project_root: Path | None = None,
    dry_run: bool = False,
) -> BatchRunReport:
    """Execute all jobs in a BatchManifest, run optional regression gates, and aggregate trends."""
    t0 = time.perf_counter()
    root = project_root if project_root is not None else _PROJECT_ROOT
    batch_dir = _resolve_path(output_root or manifest.output_root, root).resolve()
    runs_dir = batch_dir / "runs"
    batch_dir.mkdir(parents=True, exist_ok=True)

    policy: RegressionPolicy | None = None
    if manifest.policy_path:
        policy = load_regression_policy(_resolve_path(manifest.policy_path, root))

    outcomes: list[BatchJobOutcome] = []
    completed_run_dirs: dict[str, Path] = {}

    for job in manifest.jobs:
        mode = "multi_camera" if job.is_multi_camera else "single_camera"
        if not job.enabled:
            outcomes.append(
                BatchJobOutcome(
                    run_id=job.run_id,
                    status="skipped",
                    mode=mode,
                    error="disabled in manifest",
                )
            )
            continue

        resolved_videos = [_resolve_path(v, root) for v in job.videos]
        if dry_run:
            missing = [str(v) for v in resolved_videos if not v.exists()]
            if missing:
                outcomes.append(
                    BatchJobOutcome(
                        run_id=job.run_id,
                        status="failed",
                        mode=mode,
                        error=f"missing video source(s): {', '.join(missing)}",
                    )
                )
            else:
                outcomes.append(
                    BatchJobOutcome(
                        run_id=job.run_id,
                        status="skipped",
                        mode=mode,
                        error="dry-run validated",
                    )
                )
            continue

        job_t0 = time.perf_counter()
        try:
            base_cfg = (
                load_pipeline_config(_resolve_path(job.config_path, root))
                if job.config_path
                else PipelineConfig()
            )
            cfg = replace(
                base_cfg,
                max_frames=(
                    job.max_frames
                    if job.max_frames is not None
                    else base_cfg.max_frames
                ),
                save_annotated_video=job.save_annotated_video,
            )

            if job.is_multi_camera:
                res_mc = run_multi_camera_pipeline(
                    resolved_videos,
                    cfg,
                    camera_ids=list(job.cameras) if job.cameras else None,
                    output_root=runs_dir,
                    run_id=job.run_id,
                    project_root=root,
                    topology_path=(
                        _resolve_path(job.topology_path, root)
                        if job.topology_path
                        else None
                    ),
                    validate_topology=job.validate_topology,
                    auto_calibrate_clocks=job.auto_calibrate_clocks,
                )
                run_dir_str = res_mc.run_dir
                db_path_str = res_mc.db_path
                tracks_cnt = res_mc.total_tracks
                events_cnt = res_mc.total_events
                insights_cnt = res_mc.total_insights
                cc_tr_cnt = res_mc.cross_camera_transitions_count
            else:
                res_sc = run_pipeline(
                    resolved_videos[0],
                    cfg,
                    output_root=runs_dir,
                    run_id=job.run_id,
                    project_root=root,
                )
                run_dir_str = res_sc.run_dir
                db_path_str = res_sc.db_path
                tracks_cnt = res_sc.tracks_count
                events_cnt = res_sc.events_count
                insights_cnt = res_sc.insights_count
                cc_tr_cnt = 0

            completed_run_dirs[job.run_id] = Path(run_dir_str)
            status = "succeeded"
            reg_passed: bool | None = None
            err_msg = ""

            if job.baseline_run_id:
                base_dir = completed_run_dirs.get(job.baseline_run_id) or _resolve_path(
                    job.baseline_run_id, root
                )
                cmp_out = (
                    batch_dir
                    / "comparisons"
                    / f"{Path(job.baseline_run_id).name}_vs_{job.run_id}"
                )
                cmp_report = compare_runs(
                    base_dir,
                    run_dir_str,
                    output_dir=cmp_out,
                    render_heatmap_diff=False,
                    policy=policy or RegressionPolicy(),
                )
                if cmp_report.regression_gate is not None:
                    reg_passed = cmp_report.regression_gate.passed
                    if not reg_passed:
                        status = "regressed"
                        rules = ", ".join(
                            v.rule_name for v in cmp_report.regression_gate.violations
                        )
                        err_msg = f"regression gate failed: {rules}"

            outcomes.append(
                BatchJobOutcome(
                    run_id=job.run_id,
                    status=status,
                    mode=mode,
                    run_dir=run_dir_str,
                    db_path=db_path_str,
                    elapsed_seconds=time.perf_counter() - job_t0,
                    tracks_count=tracks_cnt,
                    events_count=events_cnt,
                    insights_count=insights_cnt,
                    cross_camera_transitions_count=cc_tr_cnt,
                    regression_passed=reg_passed,
                    error=err_msg,
                )
            )
        except (
            FileNotFoundError,
            OSError,
            ValueError,
            TypeError,
            KeyError,
            RuntimeError,
        ) as exc:
            outcomes.append(
                BatchJobOutcome(
                    run_id=job.run_id,
                    status="failed",
                    mode=mode,
                    elapsed_seconds=time.perf_counter() - job_t0,
                    error=f"{type(exc).__name__}: {exc}",
                )
            )

    trends_report_path: str | None = None
    if not dry_run and manifest.run_trends and len(completed_run_dirs) >= 2:
        trends = analyze_multi_run_trends(
            list(completed_run_dirs.values()),
            z_score_threshold=manifest.z_score_threshold,
        )
        _, trends_md = write_trends_artifacts(trends, batch_dir / "trends")
        trends_report_path = str(trends_md)

    report = BatchRunReport(
        manifest_name=manifest.name,
        batch_dir=str(batch_dir),
        total_jobs=len(outcomes),
        succeeded_count=sum(1 for o in outcomes if o.status == "succeeded"),
        regressed_count=sum(1 for o in outcomes if o.status == "regressed"),
        failed_count=sum(1 for o in outcomes if o.status == "failed"),
        skipped_count=sum(1 for o in outcomes if o.status == "skipped"),
        elapsed_seconds=time.perf_counter() - t0,
        outcomes=tuple(outcomes),
        trends_report_path=trends_report_path,
    )
    write_batch_artifacts(report, batch_dir)
    return report
