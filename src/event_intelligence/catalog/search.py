"""Federated cross-run search over events, behavioral insights, and journeys."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path
from typing import Any

from event_intelligence.catalog.discovery import (
    _column_names,
    _normalize_roots,
    _table_names,
    discover_run_dirs,
)
from event_intelligence.catalog.types import (
    FederatedEventHit,
    FederatedInsightHit,
    FederatedJourneyHit,
    FederatedSearchReport,
)


def resolve_evidence_path(run_dir: Path, raw_path: str, *, camera_id: str = "") -> str:
    """Resolve a stored evidence path relative to ``run_dir`` or its camera subdir."""
    cleaned = raw_path.strip()
    if not cleaned:
        return ""
    candidate = Path(cleaned)
    if candidate.is_absolute():
        return candidate.as_posix()
    rel = (run_dir / candidate).resolve()
    if rel.exists():
        return rel.as_posix()
    if camera_id.strip():
        cam_rel = (run_dir / "cameras" / camera_id.strip() / candidate).resolve()
        if cam_rel.exists():
            return cam_rel.as_posix()
    cwd_candidate = candidate.resolve()
    if cwd_candidate.exists():
        return cwd_candidate.as_posix()
    return rel.as_posix()


def _matches_run_filter(run_id: str, run_id_filter: str | None) -> bool:
    if not run_id_filter:
        return True
    return run_id_filter.lower() in run_id.lower()


def search_catalog_events(
    roots: Sequence[str | Path] | str | Path,
    *,
    event_type: str | None = None,
    zone_id: str | None = None,
    camera_id: str | None = None,
    track_id: int | None = None,
    min_duration: float | None = None,
    start_time: float | None = None,
    end_time: float | None = None,
    has_clip: bool = False,
    run_id_filter: str | None = None,
    limit: int | None = None,
    recursive: bool = True,
) -> FederatedSearchReport:
    """Execute a federated event query across all healthy discovered runs."""
    normalized = _normalize_roots(roots)
    run_dirs = discover_run_dirs(normalized, recursive=recursive)

    hits: list[FederatedEventHit] = []
    matched_runs: set[str] = set()
    scanned = 0

    for run_dir in run_dirs:
        run_id = run_dir.name
        if not _matches_run_filter(run_id, run_id_filter):
            continue
        db_path = run_dir / "intelligence.db"
        if not db_path.is_file():
            continue
        scanned += 1
        try:
            with closing(sqlite3.connect(str(db_path))) as conn:
                tables = _table_names(conn)
                if "events" not in tables:
                    continue
                cols = _column_names(conn, "events")
                has_cam = "camera_id" in cols
                has_clip_col = "video_clip_path" in cols
                has_story_col = "storyboard_path" in cols

                select_cols = [
                    "event_id",
                    "camera_id" if has_cam else "''",
                    "event_type",
                    "track_id",
                    "zone_id",
                    "start_time",
                    "end_time",
                    "duration_seconds",
                    "snapshot_path",
                    "crop_path",
                    "video_clip_path" if has_clip_col else "''",
                    "storyboard_path" if has_story_col else "''",
                ]
                clauses: list[str] = []
                params: list[Any] = []
                if event_type is not None:
                    clauses.append("event_type = ?")
                    params.append(event_type)
                if zone_id is not None:
                    clauses.append("zone_id = ?")
                    params.append(zone_id)
                if camera_id is not None:
                    if not has_cam:
                        continue
                    clauses.append("camera_id = ?")
                    params.append(camera_id)
                if track_id is not None:
                    clauses.append("track_id = ?")
                    params.append(int(track_id))
                if min_duration is not None:
                    clauses.append("duration_seconds >= ?")
                    params.append(float(min_duration))
                if start_time is not None:
                    clauses.append("end_time >= ?")
                    params.append(float(start_time))
                if end_time is not None:
                    clauses.append("start_time <= ?")
                    params.append(float(end_time))
                if has_clip:
                    if not has_clip_col:
                        continue
                    clauses.append(
                        "video_clip_path IS NOT NULL AND TRIM(video_clip_path) != ''"
                    )

                sql = f"SELECT {', '.join(select_cols)} FROM events"
                if clauses:
                    sql += " WHERE " + " AND ".join(clauses)
                sql += " ORDER BY start_time ASC, event_id ASC"

                rows = conn.execute(sql, params).fetchall()
                for row in rows:
                    snap_raw = str(row[8] or "")
                    clip_raw = str(row[10] or "")
                    hits.append(
                        FederatedEventHit(
                            run_id=run_id,
                            run_dir=run_dir.as_posix(),
                            event_id=str(row[0]),
                            camera_id=str(row[1] or ""),
                            event_type=str(row[2]),
                            track_id=int(row[3]),
                            zone_id=str(row[4]),
                            start_time=float(row[5]),
                            end_time=float(row[6]),
                            duration_seconds=float(row[7]),
                            snapshot_path=snap_raw,
                            crop_path=str(row[9] or ""),
                            video_clip_path=clip_raw,
                            storyboard_path=str(row[11] or ""),
                            resolved_snapshot_path=resolve_evidence_path(
                                run_dir, snap_raw, camera_id=str(row[1] or "")
                            ),
                            resolved_clip_path=resolve_evidence_path(
                                run_dir, clip_raw, camera_id=str(row[1] or "")
                            ),
                        )
                    )
                    matched_runs.add(run_dir.as_posix())
        except (sqlite3.DatabaseError, OSError):
            continue

    hits.sort(key=lambda h: (h.start_time, h.run_id, h.event_id))
    if limit is not None and limit >= 0:
        hits = hits[:limit]
        matched_runs = {h.run_dir for h in hits}

    filters: dict[str, Any] = {
        k: v
        for k, v in {
            "event_type": event_type,
            "zone_id": zone_id,
            "camera_id": camera_id,
            "track_id": track_id,
            "min_duration": min_duration,
            "start_time": start_time,
            "end_time": end_time,
            "has_clip": has_clip or None,
            "run_id_filter": run_id_filter,
            "limit": limit,
        }.items()
        if v is not None
    }
    return FederatedSearchReport(
        roots=tuple(p.as_posix() for p in normalized),
        query_kind="events",
        scanned_runs=scanned,
        matched_runs=len(matched_runs),
        filters=filters,
        events=tuple(hits),
    )


def search_catalog_insights(
    roots: Sequence[str | Path] | str | Path,
    *,
    insight_type: str | None = None,
    severity: str | None = None,
    zone_id: str | None = None,
    camera_id: str | None = None,
    run_id_filter: str | None = None,
    limit: int | None = None,
    recursive: bool = True,
) -> FederatedSearchReport:
    """Execute a federated behavioral-insight query across all healthy runs."""
    normalized = _normalize_roots(roots)
    run_dirs = discover_run_dirs(normalized, recursive=recursive)

    hits: list[FederatedInsightHit] = []
    matched_runs: set[str] = set()
    scanned = 0

    for run_dir in run_dirs:
        run_id = run_dir.name
        if not _matches_run_filter(run_id, run_id_filter):
            continue
        db_path = run_dir / "intelligence.db"
        if not db_path.is_file():
            continue
        scanned += 1
        try:
            with closing(sqlite3.connect(str(db_path))) as conn:
                tables = _table_names(conn)
                if "insights" not in tables:
                    continue
                cols = _column_names(conn, "insights")
                has_cam = "camera_id" in cols

                clauses: list[str] = []
                params: list[Any] = []
                if insight_type is not None:
                    clauses.append("insight_type = ?")
                    params.append(insight_type)
                if severity is not None:
                    clauses.append("LOWER(severity) = LOWER(?)")
                    params.append(severity)
                if zone_id is not None:
                    clauses.append("zone_id = ?")
                    params.append(zone_id)
                if camera_id is not None:
                    if not has_cam:
                        continue
                    clauses.append("camera_id = ?")
                    params.append(camera_id)

                cam_expr = "camera_id" if has_cam else "''"
                sql = (
                    f"SELECT insight_id, {cam_expr}, insight_type, severity, "
                    "track_id, zone_id, start_time, end_time, duration, description "
                    "FROM insights"
                )
                if clauses:
                    sql += " WHERE " + " AND ".join(clauses)
                sql += " ORDER BY start_time ASC, insight_id ASC"

                rows = conn.execute(sql, params).fetchall()
                for row in rows:
                    hits.append(
                        FederatedInsightHit(
                            run_id=run_id,
                            run_dir=run_dir.as_posix(),
                            insight_id=str(row[0]),
                            camera_id=str(row[1] or ""),
                            insight_type=str(row[2]),
                            severity=str(row[3]),
                            track_id=int(row[4]) if row[4] is not None else None,
                            zone_id=str(row[5] or ""),
                            start_time=float(row[6]),
                            end_time=float(row[7]),
                            duration=float(row[8]),
                            description=str(row[9] or ""),
                        )
                    )
                    matched_runs.add(run_dir.as_posix())
        except (sqlite3.DatabaseError, OSError):
            continue

    hits.sort(key=lambda h: (h.start_time, h.run_id, h.insight_id))
    if limit is not None and limit >= 0:
        hits = hits[:limit]
        matched_runs = {h.run_dir for h in hits}

    filters: dict[str, Any] = {
        k: v
        for k, v in {
            "insight_type": insight_type,
            "severity": severity,
            "zone_id": zone_id,
            "camera_id": camera_id,
            "run_id_filter": run_id_filter,
            "limit": limit,
        }.items()
        if v is not None
    }
    return FederatedSearchReport(
        roots=tuple(p.as_posix() for p in normalized),
        query_kind="insights",
        scanned_runs=scanned,
        matched_runs=len(matched_runs),
        filters=filters,
        insights=tuple(hits),
    )


def search_catalog_journeys(
    roots: Sequence[str | Path] | str | Path,
    *,
    camera_id: str | None = None,
    min_hops: int | None = None,
    min_confidence: float | None = None,
    run_id_filter: str | None = None,
    limit: int | None = None,
    recursive: bool = True,
) -> FederatedSearchReport:
    """Execute a federated cross-camera journey query across all healthy runs."""
    normalized = _normalize_roots(roots)
    run_dirs = discover_run_dirs(normalized, recursive=recursive)

    hits: list[FederatedJourneyHit] = []
    matched_runs: set[str] = set()
    scanned = 0

    for run_dir in run_dirs:
        run_id = run_dir.name
        if not _matches_run_filter(run_id, run_id_filter):
            continue
        db_path = run_dir / "intelligence.db"
        if not db_path.is_file():
            continue
        scanned += 1
        try:
            with closing(sqlite3.connect(str(db_path))) as conn:
                tables = _table_names(conn)
                if "cross_camera_journeys" not in tables:
                    continue

                clauses: list[str] = []
                params: list[Any] = []
                if min_hops is not None:
                    clauses.append("hop_count >= ?")
                    params.append(int(min_hops))
                if min_confidence is not None:
                    clauses.append("avg_confidence >= ?")
                    params.append(float(min_confidence))

                sql = (
                    "SELECT journey_id, hop_count, cameras_visited_json, "
                    "start_time, end_time, total_span_seconds, avg_confidence "
                    "FROM cross_camera_journeys"
                )
                if clauses:
                    sql += " WHERE " + " AND ".join(clauses)
                sql += " ORDER BY start_time ASC, journey_id ASC"

                rows = conn.execute(sql, params).fetchall()
                for row in rows:
                    try:
                        parsed_cams = json.loads(str(row[2] or "[]"))
                        cams = tuple(str(c) for c in parsed_cams)
                    except (json.JSONDecodeError, TypeError):
                        cams = ()
                    if camera_id is not None and camera_id not in cams:
                        continue
                    hits.append(
                        FederatedJourneyHit(
                            run_id=run_id,
                            run_dir=run_dir.as_posix(),
                            journey_id=str(row[0]),
                            hop_count=int(row[1]),
                            cameras=cams,
                            start_time=float(row[3]),
                            end_time=float(row[4]),
                            total_duration_seconds=float(row[5]),
                            mean_confidence=float(row[6]),
                        )
                    )
                    matched_runs.add(run_dir.as_posix())
        except (sqlite3.DatabaseError, OSError):
            continue

    hits.sort(key=lambda h: (h.start_time, h.run_id, h.journey_id))
    if limit is not None and limit >= 0:
        hits = hits[:limit]
        matched_runs = {h.run_dir for h in hits}

    filters: dict[str, Any] = {
        k: v
        for k, v in {
            "camera_id": camera_id,
            "min_hops": min_hops,
            "min_confidence": min_confidence,
            "run_id_filter": run_id_filter,
            "limit": limit,
        }.items()
        if v is not None
    }
    return FederatedSearchReport(
        roots=tuple(p.as_posix() for p in normalized),
        query_kind="journeys",
        scanned_runs=scanned,
        matched_runs=len(matched_runs),
        filters=filters,
        journeys=tuple(hits),
    )
