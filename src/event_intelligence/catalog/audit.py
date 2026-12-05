"""Cross-run SQLite schema and visual evidence integrity auditing."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path

from event_intelligence.catalog.discovery import (
    _column_names,
    _normalize_roots,
    _table_names,
    discover_run_dirs,
)
from event_intelligence.catalog.search import resolve_evidence_path
from event_intelligence.catalog.types import (
    CatalogAuditReport,
    RunAuditFinding,
    RunAuditResult,
)

_EVIDENCE_COLUMNS: tuple[tuple[str, str], ...] = (
    ("snapshot_path", "snapshot"),
    ("crop_path", "crop"),
    ("video_clip_path", "video_clip"),
    ("storyboard_path", "storyboard"),
)


def audit_run(run_dir: str | Path) -> RunAuditResult:
    """Audit a single pipeline run for SQLite health, metadata, and visual evidence."""
    resolved = Path(run_dir).resolve()
    run_id = resolved.name
    db_path = resolved / "intelligence.db"
    findings: list[RunAuditFinding] = []
    checked = 0
    missing = 0
    empty = 0

    if not (resolved / "run_config.yaml").is_file():
        findings.append(
            RunAuditFinding(
                run_id=run_id,
                severity="warning",
                category="missing_metadata",
                message="run_config.yaml is missing from run directory",
                artifact_path=(resolved / "run_config.yaml").as_posix(),
            )
        )
    has_analytics = (resolved / "analytics_summary.json").is_file() or any(
        (resolved / "cameras").glob("*/analytics_summary.json")
    )
    if not has_analytics:
        findings.append(
            RunAuditFinding(
                run_id=run_id,
                severity="warning",
                category="missing_metadata",
                message="analytics_summary.json is missing from run directory",
                artifact_path=(resolved / "analytics_summary.json").as_posix(),
            )
        )

    if not db_path.is_file():
        findings.append(
            RunAuditFinding(
                run_id=run_id,
                severity="error",
                category="missing_database",
                message="intelligence.db does not exist",
                artifact_path=db_path.as_posix(),
            )
        )
        return RunAuditResult(
            run_id=run_id,
            run_dir=resolved.as_posix(),
            status="fail",
            findings=tuple(findings),
        )

    try:
        with closing(sqlite3.connect(str(db_path))) as conn:
            tables = _table_names(conn)
            for required_table in ("events", "tracks"):
                if required_table not in tables:
                    findings.append(
                        RunAuditFinding(
                            run_id=run_id,
                            severity="error",
                            category="schema_missing_table",
                            message=f"Required table {required_table!r} missing in intelligence.db",
                            artifact_path=db_path.as_posix(),
                        )
                    )

            if "events" in tables:
                cols = _column_names(conn, "events")
                has_cam = "camera_id" in cols
                present_ev_cols = [
                    (col, label) for col, label in _EVIDENCE_COLUMNS if col in cols
                ]
                select_fields = [
                    "event_id",
                    "camera_id" if has_cam else "''",
                    "start_time",
                    "end_time",
                    "duration_seconds",
                ] + [col for col, _ in present_ev_cols]
                rows = conn.execute(
                    f"SELECT {', '.join(select_fields)} FROM events ORDER BY event_id"
                ).fetchall()

                for row in rows:
                    event_id = str(row[0])
                    cam_id = str(row[1] or "")
                    start_t = float(row[2])
                    end_t = float(row[3])
                    dur = float(row[4])
                    if dur < 0.0 or end_t < start_t:
                        findings.append(
                            RunAuditFinding(
                                run_id=run_id,
                                severity="error",
                                category="invalid_event_timing",
                                message=(
                                    f"Event {event_id} has invalid timing "
                                    f"(start={start_t:.2f}, end={end_t:.2f}, dur={dur:.2f})"
                                ),
                                artifact_path=db_path.as_posix(),
                            )
                        )

                    for idx, (_, label) in enumerate(present_ev_cols, start=5):
                        raw_path = str(row[idx] or "").strip()
                        if not raw_path:
                            continue
                        checked += 1
                        target = Path(
                            resolve_evidence_path(resolved, raw_path, camera_id=cam_id)
                        )
                        if not target.is_file():
                            missing += 1
                            findings.append(
                                RunAuditFinding(
                                    run_id=run_id,
                                    severity="error",
                                    category="missing_evidence",
                                    message=(
                                        f"Event {event_id} {label} file does not exist: "
                                        f"{raw_path}"
                                    ),
                                    artifact_path=target.as_posix(),
                                )
                            )
                        elif target.stat().st_size == 0:
                            empty += 1
                            findings.append(
                                RunAuditFinding(
                                    run_id=run_id,
                                    severity="error",
                                    category="empty_evidence",
                                    message=(
                                        f"Event {event_id} {label} file is empty (0 bytes): "
                                        f"{raw_path}"
                                    ),
                                    artifact_path=target.as_posix(),
                                )
                            )
    except (sqlite3.DatabaseError, OSError) as exc:
        findings.append(
            RunAuditFinding(
                run_id=run_id,
                severity="error",
                category="database_error",
                message=f"Failed to read intelligence.db: {type(exc).__name__}: {exc}",
                artifact_path=db_path.as_posix(),
            )
        )

    has_errors = any(f.severity == "error" for f in findings)
    has_warnings = any(f.severity == "warning" for f in findings)
    status = "fail" if has_errors else ("warn" if has_warnings else "pass")

    return RunAuditResult(
        run_id=run_id,
        run_dir=resolved.as_posix(),
        status=status,
        checked_evidence_paths=checked,
        missing_evidence_paths=missing,
        empty_evidence_paths=empty,
        findings=tuple(findings),
    )


def audit_catalog(
    roots: Sequence[str | Path] | str | Path,
    *,
    run_id_filter: str | None = None,
    recursive: bool = True,
) -> CatalogAuditReport:
    """Audit all discovered pipeline runs under one or more root directories."""
    normalized = _normalize_roots(roots)
    run_dirs = discover_run_dirs(normalized, recursive=recursive)
    results: list[RunAuditResult] = []
    for run_dir in run_dirs:
        if run_id_filter and run_id_filter.lower() not in run_dir.name.lower():
            continue
        results.append(audit_run(run_dir))
    return CatalogAuditReport(
        roots=tuple(p.as_posix() for p in normalized),
        run_results=tuple(results),
    )
