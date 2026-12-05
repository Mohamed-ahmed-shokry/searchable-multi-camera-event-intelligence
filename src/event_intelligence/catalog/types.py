"""Data models for multi-run intelligence catalog, federated search, and integrity audit."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CatalogRunEntry:
    """Summary metadata for a single discovered pipeline run directory."""

    run_id: str
    run_dir: str
    db_path: str
    camera_ids: tuple[str, ...] = ()
    event_count: int = 0
    track_count: int = 0
    insight_count: int = 0
    transition_count: int = 0
    journey_count: int = 0
    clip_count: int = 0
    has_config: bool = False
    has_analytics: bool = False
    has_report: bool = False
    schema_ok: bool = True
    error: str | None = None

    @property
    def camera_count(self) -> int:
        return len(self.camera_ids)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "run_dir": self.run_dir,
            "db_path": self.db_path,
            "camera_ids": list(self.camera_ids),
            "camera_count": self.camera_count,
            "event_count": self.event_count,
            "track_count": self.track_count,
            "insight_count": self.insight_count,
            "transition_count": self.transition_count,
            "journey_count": self.journey_count,
            "clip_count": self.clip_count,
            "has_config": self.has_config,
            "has_analytics": self.has_analytics,
            "has_report": self.has_report,
            "schema_ok": self.schema_ok,
            "error": self.error,
        }


@dataclass(frozen=True)
class CatalogIndex:
    """Aggregated index of all discovered pipeline runs across one or more roots."""

    roots: tuple[str, ...] = ()
    runs: tuple[CatalogRunEntry, ...] = ()

    @property
    def total_runs(self) -> int:
        return len(self.runs)

    @property
    def healthy_runs(self) -> int:
        return sum(1 for r in self.runs if r.schema_ok)

    @property
    def unhealthy_runs(self) -> int:
        return sum(1 for r in self.runs if not r.schema_ok)

    @property
    def total_events(self) -> int:
        return sum(r.event_count for r in self.runs)

    @property
    def total_tracks(self) -> int:
        return sum(r.track_count for r in self.runs)

    @property
    def total_insights(self) -> int:
        return sum(r.insight_count for r in self.runs)

    @property
    def total_transitions(self) -> int:
        return sum(r.transition_count for r in self.runs)

    @property
    def total_journeys(self) -> int:
        return sum(r.journey_count for r in self.runs)

    @property
    def total_clips(self) -> int:
        return sum(r.clip_count for r in self.runs)

    def to_dict(self) -> dict[str, Any]:
        return {
            "roots": list(self.roots),
            "total_runs": self.total_runs,
            "healthy_runs": self.healthy_runs,
            "unhealthy_runs": self.unhealthy_runs,
            "total_events": self.total_events,
            "total_tracks": self.total_tracks,
            "total_insights": self.total_insights,
            "total_transitions": self.total_transitions,
            "total_journeys": self.total_journeys,
            "total_clips": self.total_clips,
            "runs": [r.to_dict() for r in self.runs],
        }


@dataclass(frozen=True)
class FederatedEventHit:
    """Single event record matched across a federated multi-run search."""

    run_id: str
    run_dir: str
    event_id: str
    event_type: str
    camera_id: str
    track_id: int
    zone_id: str
    line_id: str
    direction: str
    start_time: float
    end_time: float
    duration_seconds: float
    snapshot_path: str = ""
    crop_path: str = ""
    video_clip_path: str = ""
    storyboard_path: str = ""
    resolved_snapshot_path: str = ""
    resolved_clip_path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "run_dir": self.run_dir,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "camera_id": self.camera_id,
            "track_id": self.track_id,
            "zone_id": self.zone_id,
            "line_id": self.line_id,
            "direction": self.direction,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_seconds": self.duration_seconds,
            "snapshot_path": self.snapshot_path,
            "crop_path": self.crop_path,
            "video_clip_path": self.video_clip_path,
            "storyboard_path": self.storyboard_path,
            "resolved_snapshot_path": self.resolved_snapshot_path,
            "resolved_clip_path": self.resolved_clip_path,
        }


@dataclass(frozen=True)
class FederatedInsightHit:
    """Single behavioral insight matched across a federated multi-run search."""

    run_id: str
    run_dir: str
    insight_id: str
    insight_type: str
    severity: str
    camera_id: str
    zone_id: str
    start_time: float
    end_time: float
    summary: str
    involved_track_ids: tuple[int, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "run_dir": self.run_dir,
            "insight_id": self.insight_id,
            "insight_type": self.insight_type,
            "severity": self.severity,
            "camera_id": self.camera_id,
            "zone_id": self.zone_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "summary": self.summary,
            "involved_track_ids": list(self.involved_track_ids),
        }


@dataclass(frozen=True)
class FederatedJourneyHit:
    """Single cross-camera journey matched across a federated multi-run search."""

    run_id: str
    run_dir: str
    journey_id: str
    hop_count: int
    cameras: tuple[str, ...]
    start_time: float
    end_time: float
    total_duration_seconds: float
    mean_confidence: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "run_dir": self.run_dir,
            "journey_id": self.journey_id,
            "hop_count": self.hop_count,
            "cameras": list(self.cameras),
            "start_time": self.start_time,
            "end_time": self.end_time,
            "total_duration_seconds": self.total_duration_seconds,
            "mean_confidence": self.mean_confidence,
        }


@dataclass(frozen=True)
class FederatedSearchReport:
    """Aggregated results of a federated search across multiple pipeline runs."""

    roots: tuple[str, ...]
    query_kind: str
    scanned_runs: int
    matched_runs: int
    filters: dict[str, Any] = field(default_factory=dict)
    events: tuple[FederatedEventHit, ...] = ()
    insights: tuple[FederatedInsightHit, ...] = ()
    journeys: tuple[FederatedJourneyHit, ...] = ()

    @property
    def total_hits(self) -> int:
        return len(self.events) + len(self.insights) + len(self.journeys)

    def to_dict(self) -> dict[str, Any]:
        return {
            "roots": list(self.roots),
            "query_kind": self.query_kind,
            "scanned_runs": self.scanned_runs,
            "matched_runs": self.matched_runs,
            "filters": dict(self.filters),
            "total_hits": self.total_hits,
            "events": [e.to_dict() for e in self.events],
            "insights": [i.to_dict() for i in self.insights],
            "journeys": [j.to_dict() for j in self.journeys],
        }


@dataclass(frozen=True)
class RunAuditFinding:
    """Single schema, evidence, or artifact integrity finding for a pipeline run."""

    run_id: str
    severity: str  # "error" | "warning"
    category: str
    message: str
    artifact_path: str = ""

    def __post_init__(self) -> None:
        if self.severity not in ("error", "warning"):
            raise ValueError(
                f"RunAuditFinding.severity must be 'error' or 'warning', got {self.severity!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
            "artifact_path": self.artifact_path,
        }


@dataclass(frozen=True)
class RunAuditResult:
    """Integrity audit outcome for a single discovered pipeline run."""

    run_id: str
    run_dir: str
    status: str  # "pass" | "warn" | "fail"
    checked_evidence_paths: int = 0
    missing_evidence_paths: int = 0
    empty_evidence_paths: int = 0
    findings: tuple[RunAuditFinding, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in ("pass", "warn", "fail"):
            raise ValueError(
                f"RunAuditResult.status must be 'pass', 'warn', or 'fail', got {self.status!r}"
            )

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "run_dir": self.run_dir,
            "status": self.status,
            "checked_evidence_paths": self.checked_evidence_paths,
            "missing_evidence_paths": self.missing_evidence_paths,
            "empty_evidence_paths": self.empty_evidence_paths,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class CatalogAuditReport:
    """Aggregated integrity audit report across all discovered pipeline runs."""

    roots: tuple[str, ...] = ()
    run_results: tuple[RunAuditResult, ...] = ()

    @property
    def total_runs(self) -> int:
        return len(self.run_results)

    @property
    def passed_runs(self) -> int:
        return sum(1 for r in self.run_results if r.status == "pass")

    @property
    def warned_runs(self) -> int:
        return sum(1 for r in self.run_results if r.status == "warn")

    @property
    def failed_runs(self) -> int:
        return sum(1 for r in self.run_results if r.status == "fail")

    @property
    def total_checked_evidence(self) -> int:
        return sum(r.checked_evidence_paths for r in self.run_results)

    @property
    def total_missing_evidence(self) -> int:
        return sum(r.missing_evidence_paths for r in self.run_results)

    @property
    def total_empty_evidence(self) -> int:
        return sum(r.empty_evidence_paths for r in self.run_results)

    @property
    def all_passed(self) -> bool:
        return self.failed_runs == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "roots": list(self.roots),
            "total_runs": self.total_runs,
            "passed_runs": self.passed_runs,
            "warned_runs": self.warned_runs,
            "failed_runs": self.failed_runs,
            "total_checked_evidence": self.total_checked_evidence,
            "total_missing_evidence": self.total_missing_evidence,
            "total_empty_evidence": self.total_empty_evidence,
            "all_passed": self.all_passed,
            "run_results": [r.to_dict() for r in self.run_results],
        }
