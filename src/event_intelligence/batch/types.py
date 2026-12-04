"""Data models for manifest-driven batch CV orchestration and multi-run sweeps."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BatchJobSpec:
    """Specification for a single-camera or multi-camera job inside a BatchManifest."""

    run_id: str
    videos: tuple[str, ...]
    cameras: tuple[str, ...] = ()
    config_path: str | None = None
    topology_path: str | None = None
    validate_topology: bool = False
    auto_calibrate_clocks: bool = False
    max_frames: int | None = None
    save_annotated_video: bool = False
    baseline_run_id: str | None = None
    enabled: bool = True

    def __post_init__(self) -> None:
        if not self.run_id.strip():
            raise ValueError("BatchJobSpec.run_id must be non-empty")
        if not self.videos:
            raise ValueError(
                f"BatchJobSpec({self.run_id!r}) must specify at least one video source"
            )
        if self.cameras and len(self.cameras) != len(self.videos):
            raise ValueError(
                f"BatchJobSpec({self.run_id!r}) cameras count ({len(self.cameras)}) "
                f"must match videos count ({len(self.videos)})"
            )
        if self.max_frames is not None and self.max_frames < 1:
            raise ValueError("BatchJobSpec.max_frames must be >= 1 when specified")

    @property
    def is_multi_camera(self) -> bool:
        return len(self.videos) > 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "videos": list(self.videos),
            "cameras": list(self.cameras),
            "config_path": self.config_path,
            "topology_path": self.topology_path,
            "validate_topology": self.validate_topology,
            "auto_calibrate_clocks": self.auto_calibrate_clocks,
            "max_frames": self.max_frames,
            "save_annotated_video": self.save_annotated_video,
            "baseline_run_id": self.baseline_run_id,
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BatchJobSpec:
        raw_videos = data.get("videos")
        if raw_videos is None and data.get("video") is not None:
            raw_videos = [data["video"]]
        videos = tuple(str(v) for v in (raw_videos or ()))
        cameras = tuple(str(c) for c in (data.get("cameras") or ()))
        max_f = data.get("max_frames")
        return cls(
            run_id=str(data["run_id"]),
            videos=videos,
            cameras=cameras,
            config_path=str(data["config_path"]) if data.get("config_path") else None,
            topology_path=(
                str(data["topology_path"]) if data.get("topology_path") else None
            ),
            validate_topology=bool(data.get("validate_topology", False)),
            auto_calibrate_clocks=bool(data.get("auto_calibrate_clocks", False)),
            max_frames=int(max_f) if max_f is not None else None,
            save_annotated_video=bool(data.get("save_annotated_video", False)),
            baseline_run_id=(
                str(data["baseline_run_id"]) if data.get("baseline_run_id") else None
            ),
            enabled=bool(data.get("enabled", True)),
        )


@dataclass(frozen=True)
class BatchManifest:
    """Declarative YAML batch manifest describing a suite of CV pipeline runs."""

    name: str = "default_batch"
    description: str = ""
    output_root: str = "outputs/batches/default_batch"
    policy_path: str | None = None
    fail_on_regression: bool = False
    run_trends: bool = True
    z_score_threshold: float = 1.5
    jobs: tuple[BatchJobSpec, ...] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("BatchManifest.name must be non-empty")
        if self.z_score_threshold <= 0.0:
            raise ValueError("BatchManifest.z_score_threshold must be > 0.0")
        seen: set[str] = set()
        for job in self.jobs:
            if job.run_id in seen:
                raise ValueError(
                    f"Duplicate job run_id in BatchManifest: {job.run_id!r}"
                )
            seen.add(job.run_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "output_root": self.output_root,
            "policy_path": self.policy_path,
            "fail_on_regression": self.fail_on_regression,
            "run_trends": self.run_trends,
            "z_score_threshold": self.z_score_threshold,
            "jobs": [job.to_dict() for job in self.jobs],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BatchManifest:
        raw_jobs = data.get("jobs") or []
        jobs = tuple(BatchJobSpec.from_dict(item) for item in raw_jobs)
        return cls(
            name=str(data.get("name", "default_batch")),
            description=str(data.get("description", "")),
            output_root=str(data.get("output_root", "outputs/batches/default_batch")),
            policy_path=str(data["policy_path"]) if data.get("policy_path") else None,
            fail_on_regression=bool(data.get("fail_on_regression", False)),
            run_trends=bool(data.get("run_trends", True)),
            z_score_threshold=float(data.get("z_score_threshold", 1.5)),
            jobs=jobs,
        )


@dataclass(frozen=True)
class BatchJobOutcome:
    """Execution outcome for one job inside a batch orchestration sweep."""

    run_id: str
    status: str
    mode: str
    run_dir: str = ""
    db_path: str = ""
    elapsed_seconds: float = 0.0
    tracks_count: int = 0
    events_count: int = 0
    insights_count: int = 0
    cross_camera_transitions_count: int = 0
    regression_passed: bool | None = None
    error: str = ""

    def __post_init__(self) -> None:
        if self.status not in {"succeeded", "regressed", "failed", "skipped"}:
            raise ValueError(f"Invalid BatchJobOutcome.status: {self.status!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "status": self.status,
            "mode": self.mode,
            "run_dir": self.run_dir,
            "db_path": self.db_path,
            "elapsed_seconds": round(self.elapsed_seconds, 4),
            "tracks_count": self.tracks_count,
            "events_count": self.events_count,
            "insights_count": self.insights_count,
            "cross_camera_transitions_count": self.cross_camera_transitions_count,
            "regression_passed": self.regression_passed,
            "error": self.error,
        }


@dataclass(frozen=True)
class BatchRunReport:
    """Aggregated summary of a completed BatchManifest execution."""

    manifest_name: str
    batch_dir: str
    total_jobs: int
    succeeded_count: int
    regressed_count: int
    failed_count: int
    skipped_count: int
    elapsed_seconds: float
    outcomes: tuple[BatchJobOutcome, ...] = field(default_factory=tuple)
    trends_report_path: str | None = None

    @property
    def all_passed(self) -> bool:
        return self.failed_count == 0 and self.regressed_count == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "manifest_name": self.manifest_name,
            "batch_dir": self.batch_dir,
            "all_passed": self.all_passed,
            "total_jobs": self.total_jobs,
            "succeeded_count": self.succeeded_count,
            "regressed_count": self.regressed_count,
            "failed_count": self.failed_count,
            "skipped_count": self.skipped_count,
            "elapsed_seconds": round(self.elapsed_seconds, 4),
            "trends_report_path": self.trends_report_path,
            "outcomes": [o.to_dict() for o in self.outcomes],
        }
