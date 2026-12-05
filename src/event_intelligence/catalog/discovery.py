"""Run discovery and catalog index construction across pipeline output directories."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path

from event_intelligence.catalog.types import CatalogIndex, CatalogRunEntry


def _normalize_roots(roots: Sequence[str | Path] | str | Path) -> tuple[Path, ...]:
    if isinstance(roots, (str, Path)):
        raw = [roots]
    else:
        raw = list(roots)
    return tuple(Path(r) for r in raw)


def discover_run_dirs(
    roots: Sequence[str | Path] | str | Path,
    *,
    recursive: bool = True,
) -> list[Path]:
    """Discover pipeline run directories containing ``intelligence.db``.

    Supports direct run directories, flat runs roots (``outputs/runs``), and
    nested batch outputs (``outputs/batches/<batch>/<run_id>``). Results are
    deduplicated by resolved path and sorted deterministically.
    """
    normalized = _normalize_roots(roots)
    seen: set[Path] = set()
    found: list[Path] = []

    for root in normalized:
        if not root.exists():
            continue
        if root.is_file():
            if root.name == "intelligence.db":
                run_dir = root.parent.resolve()
                if run_dir not in seen:
                    seen.add(run_dir)
                    found.append(run_dir)
            continue

        direct_db = root / "intelligence.db"
        if direct_db.is_file():
            run_dir = root.resolve()
            if run_dir not in seen:
                seen.add(run_dir)
                found.append(run_dir)

        if recursive:
            candidates = sorted(root.rglob("intelligence.db"))
        else:
            candidates = sorted(root.glob("*/intelligence.db"))

        for db_file in candidates:
            if not db_file.is_file():
                continue
            run_dir = db_file.parent.resolve()
            # Skip per-camera child directories inside a multi-camera run
            # (e.g. <run_dir>/cameras/<camera_id>/intelligence.db) when the
            # parent run already has a unified intelligence.db.
            if (
                run_dir.parent.name == "cameras"
                and (run_dir.parent.parent / "intelligence.db").is_file()
            ):
                continue
            if run_dir not in seen:
                seen.add(run_dir)
                found.append(run_dir)

    found.sort(key=lambda p: (p.name.lower(), p.as_posix().lower()))
    return found


def _table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {str(r[0]) for r in rows}


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {str(r[1]) for r in rows}


def _safe_count(conn: sqlite3.Connection, tables: set[str], table: str) -> int:
    if table not in tables:
        return 0
    row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
    return int(row[0]) if row else 0


def inspect_run_entry(run_dir: str | Path) -> CatalogRunEntry:
    """Inspect a single pipeline run directory and its ``intelligence.db``."""
    resolved = Path(run_dir).resolve()
    db_path = resolved / "intelligence.db"
    run_id = resolved.name

    has_config = (resolved / "run_config.yaml").is_file()
    has_analytics = (resolved / "analytics_summary.json").is_file() or any(
        (resolved / "cameras").glob("*/analytics_summary.json")
    )
    has_report = (resolved / "intelligence_report.md").is_file()

    if not db_path.is_file():
        return CatalogRunEntry(
            run_id=run_id,
            run_dir=resolved.as_posix(),
            db_path=db_path.as_posix(),
            has_config=has_config,
            has_analytics=has_analytics,
            has_report=has_report,
            schema_ok=False,
            error="Missing intelligence.db",
        )

    try:
        with closing(sqlite3.connect(str(db_path))) as conn:
            tables = _table_names(conn)
            required = {"events", "tracks"}
            missing = sorted(required - tables)
            if missing:
                return CatalogRunEntry(
                    run_id=run_id,
                    run_dir=resolved.as_posix(),
                    db_path=db_path.as_posix(),
                    has_config=has_config,
                    has_analytics=has_analytics,
                    has_report=has_report,
                    schema_ok=False,
                    error=f"Missing required tables: {', '.join(missing)}",
                )

            camera_ids: list[str] = []
            if "cameras" in tables:
                cam_rows = conn.execute(
                    "SELECT camera_id FROM cameras ORDER BY camera_id"
                ).fetchall()
                camera_ids = [str(r[0]) for r in cam_rows if str(r[0]).strip()]
            if not camera_ids and "camera_id" in _column_names(conn, "tracks"):
                trk_cams = conn.execute(
                    "SELECT DISTINCT camera_id FROM tracks "
                    "WHERE camera_id != '' ORDER BY camera_id"
                ).fetchall()
                camera_ids = [str(r[0]) for r in trk_cams]

            event_count = _safe_count(conn, tables, "events")
            track_count = _safe_count(conn, tables, "tracks")
            insight_count = _safe_count(conn, tables, "insights")
            transition_count = _safe_count(conn, tables, "cross_camera_transitions")
            journey_count = _safe_count(conn, tables, "cross_camera_journeys")

            clip_count = 0
            event_cols = _column_names(conn, "events")
            if "video_clip_path" in event_cols:
                row = conn.execute(
                    "SELECT COUNT(*) FROM events "
                    "WHERE video_clip_path IS NOT NULL AND TRIM(video_clip_path) != ''"
                ).fetchone()
                clip_count = int(row[0]) if row else 0

            return CatalogRunEntry(
                run_id=run_id,
                run_dir=resolved.as_posix(),
                db_path=db_path.as_posix(),
                camera_ids=tuple(camera_ids),
                event_count=event_count,
                track_count=track_count,
                insight_count=insight_count,
                transition_count=transition_count,
                journey_count=journey_count,
                clip_count=clip_count,
                has_config=has_config,
                has_analytics=has_analytics,
                has_report=has_report,
                schema_ok=True,
                error=None,
            )
    except (sqlite3.DatabaseError, OSError) as exc:
        return CatalogRunEntry(
            run_id=run_id,
            run_dir=resolved.as_posix(),
            db_path=db_path.as_posix(),
            has_config=has_config,
            has_analytics=has_analytics,
            has_report=has_report,
            schema_ok=False,
            error=f"{type(exc).__name__}: {exc}",
        )


def build_catalog_index(
    roots: Sequence[str | Path] | str | Path,
    *,
    recursive: bool = True,
) -> CatalogIndex:
    """Discover and index all pipeline runs under one or more root directories."""
    normalized = _normalize_roots(roots)
    run_dirs = discover_run_dirs(normalized, recursive=recursive)
    entries = tuple(inspect_run_entry(d) for d in run_dirs)
    return CatalogIndex(
        roots=tuple(p.as_posix() for p in normalized),
        runs=entries,
    )
