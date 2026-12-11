"""OpenCV visual privacy redaction for packaged evidence snapshots."""

from __future__ import annotations

import shutil
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path

import cv2
import numpy as np

from event_intelligence.cases.types import BoundingBox, RedactionConfig


def clamp_box(
    box: BoundingBox,
    width: int,
    height: int,
    padding_px: int = 0,
) -> tuple[int, int, int, int] | None:
    """Clamp a bounding box with optional padding to valid integer image bounds."""
    if width <= 0 or height <= 0:
        return None
    x1 = max(0, int(np.floor(box.x1)) - padding_px)
    y1 = max(0, int(np.floor(box.y1)) - padding_px)
    x2 = min(width, int(np.ceil(box.x2)) + padding_px)
    y2 = min(height, int(np.ceil(box.y2)) + padding_px)
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1, y1, x2, y2)


def _apply_region_redaction(
    roi: np.ndarray,
    config: RedactionConfig,
) -> np.ndarray:
    """Apply Gaussian blur or block pixelation to a single image ROI."""
    roi_h, roi_w = roi.shape[:2]
    if roi_h < 2 or roi_w < 2:
        return roi.copy()

    if config.method == "pixelate":
        block = max(2, config.pixel_block_size)
        small_w = max(1, roi_w // block)
        small_h = max(1, roi_h // block)
        down = cv2.resize(roi, (small_w, small_h), interpolation=cv2.INTER_AREA)
        return cv2.resize(down, (roi_w, roi_h), interpolation=cv2.INTER_NEAREST)

    k = config.kernel_size
    return cv2.GaussianBlur(roi, (k, k), 0)


def redact_image_regions(
    image: np.ndarray,
    boxes: Sequence[BoundingBox],
    config: RedactionConfig,
    *,
    subject_track_id: int | None = None,
) -> tuple[np.ndarray, tuple[int, ...]]:
    """Redact person bounding boxes in ``image`` according to ``config``.

    Returns ``(redacted_image, redacted_track_ids)``. The input array is never
    mutated in place.
    """
    output = image.copy()
    if config.mode == "none" or not boxes:
        return output, ()

    height, width = output.shape[:2]
    redacted_ids: list[int] = []

    for box in boxes:
        if (
            config.mode == "bystanders"
            and subject_track_id is not None
            and box.track_id == subject_track_id
        ):
            continue
        clamped = clamp_box(
            box, width=width, height=height, padding_px=config.padding_px
        )
        if clamped is None:
            continue
        x1, y1, x2, y2 = clamped
        output[y1:y2, x1:x2] = _apply_region_redaction(output[y1:y2, x1:x2], config)
        redacted_ids.append(box.track_id)

    return output, tuple(sorted(set(redacted_ids)))


def _table_has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    """Return True if ``table`` exists and has ``column``."""
    cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    return column in cols


def _resolve_target_frame_id(
    conn: sqlite3.Connection,
    camera_id: str,
    start_time: float,
    end_time: float,
    subject_track_id: int | None,
    *,
    obs_has_cam: bool,
    traj_has_cam: bool,
    has_cameras_table: bool,
) -> int | None:
    """Resolve the most representative frame_id for an alert window."""
    midpoint = (start_time + end_time) / 2.0
    use_cam = bool(camera_id)

    if subject_track_id is not None:
        join_cam = (
            "AND t.camera_id = o.camera_id" if (obs_has_cam and traj_has_cam) else ""
        )
        where_cam = "AND o.camera_id = ?" if (use_cam and obs_has_cam) else ""
        params: list[object] = [subject_track_id, start_time, end_time]
        if where_cam:
            params.append(camera_id)
        params.append(midpoint)
        row = conn.execute(
            f"""
            SELECT o.frame_id
            FROM track_observations o
            JOIN trajectories t
              ON t.track_id = o.track_id
             AND t.frame_id = o.frame_id
             {join_cam}
            WHERE o.track_id = ?
              AND t.timestamp >= ?
              AND t.timestamp <= ?
              {where_cam}
            ORDER BY o.confidence DESC, ABS(t.timestamp - ?) ASC
            LIMIT 1
            """,
            params,
        ).fetchone()
        if row is not None:
            return int(row[0])

    traj_cam = "AND camera_id = ?" if (use_cam and traj_has_cam) else ""
    traj_params: list[object] = [start_time, end_time]
    if traj_cam:
        traj_params.append(camera_id)
    traj_params.append(midpoint)
    row = conn.execute(
        f"""
        SELECT frame_id
        FROM trajectories
        WHERE timestamp >= ? AND timestamp <= ? {traj_cam}
        ORDER BY ABS(timestamp - ?) ASC
        LIMIT 1
        """,
        traj_params,
    ).fetchone()
    if row is not None:
        return int(row[0])

    fps = 30.0
    if has_cameras_table:
        cam_clause = "WHERE camera_id = ?" if use_cam else ""
        cam_params: tuple[object, ...] = (camera_id,) if use_cam else ()
        fps_row = conn.execute(
            f"SELECT fps FROM cameras {cam_clause} LIMIT 1",
            cam_params,
        ).fetchone()
        if fps_row is not None and float(fps_row[0]) > 0:
            fps = float(fps_row[0])

    est_frame = max(0, round(midpoint * fps))
    obs_cam = "WHERE camera_id = ?" if (use_cam and obs_has_cam) else ""
    obs_params: list[object] = [camera_id] if obs_cam else []
    obs_params.append(est_frame)
    obs_row = conn.execute(
        f"""
        SELECT frame_id
        FROM track_observations
        {obs_cam}
        ORDER BY ABS(frame_id - ?) ASC
        LIMIT 1
        """,
        obs_params,
    ).fetchone()
    return int(obs_row[0]) if obs_row is not None else None


def lookup_snapshot_boxes(
    db_path: str | Path,
    *,
    camera_id: str = "",
    start_time: float = 0.0,
    end_time: float = 0.0,
    subject_track_id: int | None = None,
) -> tuple[BoundingBox, ...]:
    """Query ``intelligence.db`` for all person bounding boxes at the alert's snapshot frame."""
    path = Path(db_path)
    if not path.is_file():
        return ()

    cam_filter = "" if camera_id in ("", "default") else camera_id
    try:
        with closing(
            sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        ) as conn:
            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if "track_observations" not in tables:
                return ()
            obs_has_cam = _table_has_column(conn, "track_observations", "camera_id")
            traj_has_cam = "trajectories" in tables and _table_has_column(
                conn, "trajectories", "camera_id"
            )
            frame_id = _resolve_target_frame_id(
                conn,
                cam_filter,
                start_time,
                end_time,
                subject_track_id,
                obs_has_cam=obs_has_cam,
                traj_has_cam=traj_has_cam,
                has_cameras_table="cameras" in tables,
            )
            if frame_id is None:
                return ()
            if cam_filter and obs_has_cam:
                rows = conn.execute(
                    """
                    SELECT track_id, x1, y1, x2, y2
                    FROM track_observations
                    WHERE camera_id = ? AND frame_id = ?
                    ORDER BY track_id ASC
                    """,
                    (cam_filter, frame_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT track_id, x1, y1, x2, y2
                    FROM track_observations
                    WHERE frame_id = ?
                    ORDER BY track_id ASC
                    """,
                    (frame_id,),
                ).fetchall()
            return tuple(
                BoundingBox(
                    track_id=int(r[0]),
                    x1=float(r[1]),
                    y1=float(r[2]),
                    x2=float(r[3]),
                    y2=float(r[4]),
                )
                for r in rows
            )
    except sqlite3.Error:
        return ()


def redact_snapshot_file(
    source_path: str | Path,
    dest_path: str | Path,
    boxes: Sequence[BoundingBox],
    config: RedactionConfig,
    *,
    subject_track_id: int | None = None,
) -> tuple[bool, tuple[int, ...]]:
    """Package a snapshot file to ``dest_path``, applying redaction when configured.

    Returns ``(redaction_applied, redacted_track_ids)``. Source file is never modified.
    """
    src = Path(source_path)
    dst = Path(dest_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    if config.mode == "none" or not boxes:
        shutil.copy2(src, dst)
        return False, ()

    image = cv2.imread(str(src))
    if image is None:
        shutil.copy2(src, dst)
        return False, ()

    redacted, redacted_ids = redact_image_regions(
        image, boxes, config, subject_track_id=subject_track_id
    )
    if not redacted_ids:
        shutil.copy2(src, dst)
        return False, ()

    cv2.imwrite(str(dst), redacted)
    return True, redacted_ids
