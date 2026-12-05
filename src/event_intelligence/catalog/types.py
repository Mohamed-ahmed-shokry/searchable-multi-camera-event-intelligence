"""Data models for multi-run intelligence catalog, federated search, and integrity audit."""

from __future__ import annotations

from dataclasses import dataclass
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
