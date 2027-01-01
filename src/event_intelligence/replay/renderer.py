"""OpenCV frame annotator and deterministic MP4 video replay renderer."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import cv2
import numpy as np

from event_intelligence.cases.redaction import redact_image_regions
from event_intelligence.cases.types import BoundingBox
from event_intelligence.replay.types import (
    FrameObservation,
    ReplayConfig,
    ReplayEventWindow,
)
from event_intelligence.spatial.reason_zones_lines import (
    SceneConfig,
    draw_zones_and_lines,
)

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
