"""Read-only SQLite loader for replay observations, trajectories, and events."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from event_intelligence.replay.types import (
    FrameObservation,
    ReplayData,
    ReplayEventWindow,
)


def _table_has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    return column in cols


def load_replay_data(
    db_path: str | Path,
    *,
    camera_id: str = "",
    start_frame: int = 0,
    end_frame: int | None = None,
) -> ReplayData:
    """Load observations, trajectory points, and events from ``intelligence.db``."""
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {path}")

    cam_filter = "" if camera_id in ("", "default") else camera_id
    obs_by_frame: dict[int, list[FrameObservation]] = {}
    traj_by_frame: dict[int, list[tuple[int, float, float]]] = {}
    events: list[ReplayEventWindow] = []

    with closing(sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)) as conn:
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

        if "track_observations" in tables:
            has_cam = _table_has_column(conn, "track_observations", "camera_id")
            clauses = ["frame_id >= ?"]
            params: list[object] = [start_frame]
            if end_frame is not None:
                clauses.append("frame_id < ?")
                params.append(end_frame)
            if cam_filter and has_cam:
                clauses.append("camera_id = ?")
                params.append(cam_filter)
            where_sql = " AND ".join(clauses)
            rows = conn.execute(
                f"""
                SELECT frame_id, track_id, x1, y1, x2, y2, confidence
                FROM track_observations
                WHERE {where_sql}
                ORDER BY frame_id ASC, track_id ASC
                """,
                params,
            ).fetchall()
            for r in rows:
                fid = int(r[0])
                obs_by_frame.setdefault(fid, []).append(
                    FrameObservation(
                        frame_id=fid,
                        track_id=int(r[1]),
                        x1=float(r[2]),
                        y1=float(r[3]),
                        x2=float(r[4]),
                        y2=float(r[5]),
                        confidence=float(r[6]),
                    )
                )

        if "trajectories" in tables:
            has_cam = _table_has_column(conn, "trajectories", "camera_id")
            clauses = ["frame_id >= ?"]
            params = [start_frame]
            if end_frame is not None:
                clauses.append("frame_id < ?")
                params.append(end_frame)
            if cam_filter and has_cam:
                clauses.append("camera_id = ?")
                params.append(cam_filter)
            where_sql = " AND ".join(clauses)
            rows = conn.execute(
                f"""
                SELECT frame_id, track_id, x, y
                FROM trajectories
                WHERE {where_sql}
                ORDER BY frame_id ASC, track_id ASC
                """,
                params,
            ).fetchall()
            for r in rows:
                fid = int(r[0])
                traj_by_frame.setdefault(fid, []).append(
                    (int(r[1]), float(r[2]), float(r[3]))
                )

        if "events" in tables:
            has_cam = _table_has_column(conn, "events", "camera_id")
            if cam_filter and has_cam:
                rows = conn.execute(
                    """
                    SELECT event_id, event_type, track_id, zone_id, start_time, end_time
                    FROM events
                    WHERE camera_id = ?
                    ORDER BY start_time ASC, event_id ASC
                    """,
                    (cam_filter,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT event_id, event_type, track_id, zone_id, start_time, end_time
                    FROM events
                    ORDER BY start_time ASC, event_id ASC
                    """
                ).fetchall()
            for r in rows:
                events.append(
                    ReplayEventWindow(
                        event_id=str(r[0]),
                        event_type=str(r[1]),
                        track_id=int(r[2]),
                        zone_id=str(r[3]),
                        start_time=float(r[4]),
                        end_time=float(r[5]),
                    )
                )

    return ReplayData(
        observations_by_frame={k: tuple(v) for k, v in obs_by_frame.items()},
        trajectories_by_frame={k: tuple(v) for k, v in traj_by_frame.items()},
        events=tuple(events),
    )
