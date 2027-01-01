"""OpenCV frame annotator and deterministic MP4 video replay renderer."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import cv2
import numpy as np

from event_intelligence.cases.packager import compute_file_sha256
from event_intelligence.cases.redaction import redact_image_regions
from event_intelligence.cases.types import BoundingBox
from event_intelligence.replay.loader import load_replay_data
from event_intelligence.replay.types import (
    FrameObservation,
    ReplayConfig,
    ReplayEventWindow,
    ReplayManifest,
)
from event_intelligence.spatial.reason_zones_lines import (
    SceneConfig,
    draw_zones_and_lines,
    load_scene_config,
)
from event_intelligence.video.video_source import VideoSource

_HIGHLIGHT_BGR = (0, 215, 255)  # Gold
_DEFAULT_BOX_BGR = (255, 190, 0)  # Cyan-blue
_TRAIL_BGR = (80, 230, 120)  # Green
_HUD_BG_BGR = (24, 24, 24)
_HUD_TEXT_BGR = (245, 245, 245)
_EVENT_BADGE_BGR = (40, 80, 230)


def _format_timestamp(seconds: float) -> str:
    mins = int(seconds // 60)
    secs = seconds - mins * 60
    return f"{mins:02d}:{secs:05.2f}"


def render_replay_frame(
    frame: np.ndarray,
    *,
    frame_id: int,
    timestamp: float,
    observations: Sequence[FrameObservation],
    trail_history: Mapping[int, Sequence[tuple[float, float]]],
    active_events: Sequence[ReplayEventWindow],
    config: ReplayConfig,
    scene_config: SceneConfig | None = None,
) -> tuple[np.ndarray, int]:
    """Render one annotated (and optionally redacted) replay frame.

    Returns ``(annotated_frame, redacted_box_count)``. Input ``frame`` is never
    mutated in place.
    """
    canvas = frame.copy()
    redacted_count = 0

    # 1. Privacy redaction first (always considers all observed people in frame)
    if config.redaction.mode != "none" and observations:
        all_boxes = [
            BoundingBox(
                track_id=obs.track_id,
                x1=obs.x1,
                y1=obs.y1,
                x2=obs.x2,
                y2=obs.y2,
            )
            for obs in observations
        ]
        canvas, redacted_ids = redact_image_regions(
            canvas,
            all_boxes,
            config.redaction,
            subject_track_id=config.highlight_track_id,
        )
        redacted_count = len(redacted_ids)

    # 2. Optional polygon zones and directed tripwire lines
    if config.show_zones and scene_config is not None:
        canvas = draw_zones_and_lines(canvas, scene_config)

    allowed_tracks = set(config.track_ids) if config.track_ids else None

    # 3. Trajectory trails
    if config.show_trails and config.trail_length > 0:
        for tid, pts in trail_history.items():
            if allowed_tracks is not None and tid not in allowed_tracks:
                continue
            if len(pts) < 2:
                continue
            tail = pts[-config.trail_length :]
            arr = np.array(
                [[round(x), round(y)] for x, y in tail],
                dtype=np.int32,
            ).reshape((-1, 1, 2))
            is_hi = config.highlight_track_id == tid
            color = _HIGHLIGHT_BGR if is_hi else _TRAIL_BGR
            thickness = 3 if is_hi else 2
            cv2.polylines(canvas, [arr], False, color, thickness, cv2.LINE_AA)

    # 4. Bounding boxes and track labels
    if config.show_boxes:
        for obs in observations:
            if allowed_tracks is not None and obs.track_id not in allowed_tracks:
                continue
            is_hi = config.highlight_track_id == obs.track_id
            color = _HIGHLIGHT_BGR if is_hi else _DEFAULT_BOX_BGR
            thickness = 3 if is_hi else 2
            p1 = (round(obs.x1), round(obs.y1))
            p2 = (round(obs.x2), round(obs.y2))
            cv2.rectangle(canvas, p1, p2, color, thickness)
            label = (
                f"ID {obs.track_id}* {obs.confidence:.2f}"
                if is_hi
                else f"ID {obs.track_id} {obs.confidence:.2f}"
            )
            cv2.putText(
                canvas,
                label,
                (p1[0], max(16, p1[1] - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                1,
                cv2.LINE_AA,
            )

    # 5. Telemetry HUD bar
    if config.show_hud:
        h, w = canvas.shape[:2]
        bar_h = min(36, max(24, h // 12))
        overlay = canvas.copy()
        cv2.rectangle(overlay, (0, 0), (w, bar_h), _HUD_BG_BGR, -1)
        cv2.addWeighted(overlay, 0.72, canvas, 0.28, 0, canvas)
        hud_parts = [
            f"F:{frame_id:05d}",
            f"T:{_format_timestamp(timestamp)}",
            f"Tracks:{len(observations)}",
        ]
        if config.camera_id:
            hud_parts.append(f"Cam:{config.camera_id}")
        if config.redaction.mode != "none":
            hud_parts.append(
                f"Redact:{config.redaction.mode}/{config.redaction.method}"
            )
        cv2.putText(
            canvas,
            " | ".join(hud_parts),
            (10, bar_h - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            _HUD_TEXT_BGR,
            1,
            cv2.LINE_AA,
        )
        if active_events:
            banner = "ACTIVE: " + ", ".join(
                f"{e.event_type}(T{e.track_id}@{e.zone_id})" for e in active_events[:3]
            )
            cv2.putText(
                canvas,
                banner,
                (10, min(h - 10, bar_h + 22)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                _EVENT_BADGE_BGR,
                2,
                cv2.LINE_AA,
            )

    return canvas, redacted_count


def _open_video_writer(
    output_path: Path,
    *,
    preferred_codec: str,
    fps: float,
    width: int,
    height: int,
) -> tuple[cv2.VideoWriter, str]:
    """Open an OpenCV VideoWriter with cross-platform codec fallback."""
    candidates = [preferred_codec]
    for fallback in ("mp4v", "MJPG"):
        if fallback not in candidates:
            candidates.append(fallback)
    for codec in candidates:
        fourcc = cv2.VideoWriter_fourcc(*codec)
        writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        if writer.isOpened():
            return writer, codec
        writer.release()
    raise OSError(
        f"Could not open VideoWriter for {output_path} with codecs {candidates}"
    )


def render_replay_video(
    video_path: str | Path,
    db_path: str | Path,
    output_video_path: str | Path,
    *,
    config: ReplayConfig | None = None,
    scene_config_path: str | Path | None = None,
    manifest_path: str | Path | None = None,
) -> ReplayManifest:
    """Render a selective, annotated, optionally redacted review video from SQLite."""
    cfg = config or ReplayConfig()
    out_video = Path(output_video_path)
    out_video.parent.mkdir(parents=True, exist_ok=True)
    scene_cfg = (
        load_scene_config(scene_config_path) if scene_config_path is not None else None
    )

    with VideoSource(video_path) as source:
        meta = source.metadata
        fps = meta.fps
        total_frames = meta.frame_count
        start_frame = (
            max(0, min(total_frames, round(cfg.start_time * fps)))
            if cfg.start_time is not None
            else 0
        )
        end_frame = (
            max(start_frame, min(total_frames, round(cfg.end_time * fps)))
            if cfg.end_time is not None
            else total_frames
        )
        if end_frame <= start_frame:
            raise ValueError(
                f"Empty frame range [{start_frame}, {end_frame}) for {video_path}"
            )

        data = load_replay_data(
            db_path,
            camera_id=cfg.camera_id,
            start_frame=start_frame,
            end_frame=end_frame,
        )

        writer, codec_used = _open_video_writer(
            out_video,
            preferred_codec=cfg.codec,
            fps=fps,
            width=meta.width,
            height=meta.height,
        )

        trail_history: dict[int, list[tuple[float, float]]] = {}
        rendered_frames = 0
        redacted_frames = 0
        seen_tracks: set[int] = set()
        seen_events: set[str] = set()

        try:
            for frame_id, frame in source.iter_frames(
                start=start_frame, stop=end_frame
            ):
                timestamp = frame_id / fps
                obs_list = data.observations_by_frame.get(frame_id, ())
                for obs in obs_list:
                    seen_tracks.add(obs.track_id)

                for tid, tx, ty in data.trajectories_by_frame.get(frame_id, ()):
                    trail_history.setdefault(tid, []).append((tx, ty))
                # Fallback: if trajectories table has no point for an observed track, use bbox foot
                if obs_list and frame_id not in data.trajectories_by_frame:
                    for obs in obs_list:
                        trail_history.setdefault(obs.track_id, []).append(
                            ((obs.x1 + obs.x2) / 2.0, obs.y2)
                        )

                active_events = [ev for ev in data.events if ev.is_active_at(timestamp)]
                for ev in active_events:
                    seen_events.add(ev.event_id)

                annotated, redacted_boxes = render_replay_frame(
                    frame,
                    frame_id=frame_id,
                    timestamp=timestamp,
                    observations=obs_list,
                    trail_history=trail_history,
                    active_events=active_events,
                    config=cfg,
                    scene_config=scene_cfg,
                )
                if redacted_boxes > 0:
                    redacted_frames += 1
                writer.write(annotated)
                rendered_frames += 1
        finally:
            writer.release()

    output_sha256 = compute_file_sha256(out_video)
    output_bytes = out_video.stat().st_size

    manifest = ReplayManifest(
        source_path=Path(video_path).resolve().as_posix(),
        db_path=Path(db_path).resolve().as_posix(),
        output_video_path=out_video.resolve().as_posix(),
        output_sha256=output_sha256,
        output_bytes=output_bytes,
        camera_id=cfg.camera_id,
        fps=fps,
        width=meta.width,
        height=meta.height,
        start_frame=start_frame,
        end_frame=end_frame,
        rendered_frames=rendered_frames,
        redacted_frames=redacted_frames,
        unique_tracks=tuple(sorted(seen_tracks)),
        active_events=tuple(sorted(seen_events)),
        codec_used=codec_used,
        config=cfg,
    )

    resolved_manifest = (
        Path(manifest_path)
        if manifest_path is not None
        else out_video.with_name("replay_manifest.json")
    )
    resolved_manifest.parent.mkdir(parents=True, exist_ok=True)
    resolved_manifest.write_text(
        json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8"
    )
    return manifest
