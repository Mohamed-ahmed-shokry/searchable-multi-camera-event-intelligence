"""Domain types for offline deterministic video replay and redacted review rendering."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from event_intelligence.cases.types import RedactionConfig


@dataclass(frozen=True, slots=True)
class ReplayConfig:
    """Configuration controlling overlays, time bounds, and privacy redaction for replay."""

    camera_id: str = ""
    track_ids: tuple[int, ...] = ()
    highlight_track_id: int | None = None
    start_time: float | None = None
    end_time: float | None = None
    trail_length: int = 25
    show_boxes: bool = True
    show_trails: bool = True
    show_zones: bool = True
    show_hud: bool = True
    redaction: RedactionConfig = field(default_factory=RedactionConfig)
    codec: str = "mp4v"

    def __post_init__(self) -> None:
        if self.trail_length < 0:
            raise ValueError("trail_length must be >= 0")
        if self.start_time is not None and self.start_time < 0.0:
            raise ValueError("start_time must be >= 0.0")
        if self.end_time is not None and self.end_time < 0.0:
            raise ValueError("end_time must be >= 0.0")
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("end_time must be greater than start_time")
        if len(self.codec.strip()) != 4:
            raise ValueError("codec must be a 4-character FourCC string (e.g. 'mp4v')")

    def to_dict(self) -> dict[str, Any]:
        """Serialize replay config to a JSON-compatible dictionary."""
        return {
            "camera_id": self.camera_id,
            "track_ids": list(self.track_ids),
            "highlight_track_id": self.highlight_track_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "trail_length": self.trail_length,
            "show_boxes": self.show_boxes,
            "show_trails": self.show_trails,
            "show_zones": self.show_zones,
            "show_hud": self.show_hud,
            "redaction": self.redaction.to_dict(),
            "codec": self.codec,
        }


@dataclass(frozen=True, slots=True)
class FrameObservation:
    """Single tracked person observation on one video frame."""

    frame_id: int
    track_id: int
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float


@dataclass(frozen=True, slots=True)
class ReplayEventWindow:
    """Stateful event window displayed in the replay HUD while active."""

    event_id: str
    event_type: str
    track_id: int
    zone_id: str
    start_time: float
    end_time: float

    def is_active_at(self, timestamp: float) -> bool:
        """Return True if ``timestamp`` falls within ``[start_time, end_time]``."""
        return self.start_time <= timestamp <= self.end_time

    def to_dict(self) -> dict[str, Any]:
        """Serialize event window to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ReplayData:
    """Loaded SQLite observations, trajectories, and events indexed for frame replay."""

    observations_by_frame: dict[int, tuple[FrameObservation, ...]]
    trajectories_by_frame: dict[int, tuple[tuple[int, float, float], ...]]
    events: tuple[ReplayEventWindow, ...] = ()


@dataclass(frozen=True, slots=True)
class ReplayManifest:
    """Deterministic provenance manifest for a rendered replay video."""

    source_path: str
    db_path: str
    output_video_path: str
    output_sha256: str
    output_bytes: int
    camera_id: str
    fps: float
    width: int
    height: int
    start_frame: int
    end_frame: int
    rendered_frames: int
    redacted_frames: int
    unique_tracks: tuple[int, ...]
    active_events: tuple[str, ...]
    codec_used: str
    config: ReplayConfig

    def to_dict(self) -> dict[str, Any]:
        """Serialize replay manifest to a JSON-compatible dictionary."""
        return {
            "schema_version": 1,
            "source_path": self.source_path,
            "db_path": self.db_path,
            "output_video_path": self.output_video_path,
            "output_sha256": self.output_sha256,
            "output_bytes": self.output_bytes,
            "camera_id": self.camera_id,
            "fps": round(self.fps, 4),
            "width": self.width,
            "height": self.height,
            "start_frame": self.start_frame,
            "end_frame": self.end_frame,
            "rendered_frames": self.rendered_frames,
            "redacted_frames": self.redacted_frames,
            "unique_tracks": list(self.unique_tracks),
            "active_events": list(self.active_events),
            "codec_used": self.codec_used,
            "config": self.config.to_dict(),
        }
