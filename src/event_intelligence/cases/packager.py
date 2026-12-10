"""Forensic case packager with SHA-256 chain-of-custody and visual redaction."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

from event_intelligence.alerts.report import ALERT_CSV_COLUMNS
from event_intelligence.alerts.types import (
    SEVERITY_RANK,
    AlertEvaluationReport,
    AlertRecord,
    RuleEvaluationSummary,
    normalize_severity,
)
from event_intelligence.cases.redaction import (
    lookup_snapshot_boxes,
    redact_snapshot_file,
)
from event_intelligence.cases.report import generate_case_dossier_markdown
from event_intelligence.cases.types import (
    CaseManifest,
    PackagedArtifact,
    RedactionConfig,
)


def compute_file_sha256(path: str | Path, *, chunk_size: int = 65536) -> str:
    """Compute the lowercase hexadecimal SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def load_alert_report_from_json(path: str | Path) -> AlertEvaluationReport:
    """Reconstruct an ``AlertEvaluationReport`` from an exported ``alerts.json`` file."""
    json_path = Path(path)
    if not json_path.is_file():
        raise FileNotFoundError(f"Alerts JSON file not found: {json_path}")

    raw = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError("Alerts JSON root must be an object")

    alerts: list[AlertRecord] = []
    for item in raw.get("alerts", []):
        if not isinstance(item, dict):
            continue
        raw_track = item.get("track_id")
        alerts.append(
            AlertRecord(
                alert_id=str(item.get("alert_id", "")),
                rule_id=str(item.get("rule_id", "")),
                rule_name=str(item.get("rule_name", "")),
                rule_kind=str(item.get("rule_kind", "")),
                severity=normalize_severity(str(item.get("severity", "info"))),
                run_id=str(item.get("run_id", "")),
                run_dir=str(item.get("run_dir", "")),
                camera_id=str(item.get("camera_id", "")),
                zone_id=str(item.get("zone_id", "")),
                track_id=int(raw_track) if raw_track is not None else None,
                start_time=float(item.get("start_time", 0.0)),
                end_time=float(item.get("end_time", 0.0)),
                hit_count=int(item.get("hit_count", 1)),
                summary=str(item.get("summary", "")),
                source_ids=tuple(str(x) for x in item.get("source_ids", ())),
                evidence_snapshots=tuple(
                    str(x) for x in item.get("evidence_snapshots", ())
                ),
                evidence_clips=tuple(str(x) for x in item.get("evidence_clips", ())),
            )
        )

    summaries: list[RuleEvaluationSummary] = []
    for item in raw.get("rule_summaries", []):
        if not isinstance(item, dict):
            continue
        summaries.append(
            RuleEvaluationSummary(
                rule_id=str(item.get("rule_id", "")),
                rule_name=str(item.get("rule_name", "")),
                rule_kind=str(item.get("rule_kind", "")),
                severity=normalize_severity(str(item.get("severity", "info"))),
                enabled=bool(item.get("enabled", True)),
                raw_matches=int(item.get("raw_matches", 0)),
                emitted_alerts=int(item.get("emitted_alerts", 0)),
                suppressed_matches=int(item.get("suppressed_matches", 0)),
            )
        )

    return AlertEvaluationReport(
        policy_id=str(raw.get("policy_id", "unknown_policy")),
        policy_name=str(raw.get("policy_name", "Imported Alerts")),
        roots=tuple(str(r) for r in raw.get("roots", ())),
        scanned_runs=int(raw.get("scanned_runs", 0)),
        alerts=tuple(alerts),
        rule_summaries=tuple(summaries),
    )


def _safe_filename(name: str) -> str:
    """Sanitize a filename to portable ASCII characters."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    return cleaned or "artifact"


def _write_case_alerts_csv(path: Path, alerts: tuple[AlertRecord, ...]) -> None:
    """Write filtered alerts to ``alerts.csv`` inside the case directory."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ALERT_CSV_COLUMNS))
        writer.writeheader()
        for alert in alerts:
            writer.writerow(
                {
                    "alert_id": alert.alert_id,
                    "severity": alert.severity,
                    "rule_id": alert.rule_id,
                    "rule_name": alert.rule_name,
                    "rule_kind": alert.rule_kind,
                    "run_id": alert.run_id,
                    "camera_id": alert.camera_id,
                    "zone_id": alert.zone_id,
                    "track_id": "" if alert.track_id is None else str(alert.track_id),
                    "start_time": f"{alert.start_time:.4f}",
                    "end_time": f"{alert.end_time:.4f}",
                    "hit_count": str(alert.hit_count),
                    "summary": alert.summary,
                    "source_ids": ";".join(alert.source_ids),
                    "evidence_snapshots": ";".join(alert.evidence_snapshots),
                    "evidence_clips": ";".join(alert.evidence_clips),
                }
            )


def build_case_package(
    report: AlertEvaluationReport,
    output_dir: str | Path,
    *,
    case_id: str | None = None,
    title: str | None = None,
    min_severity: str | None = None,
    redaction: RedactionConfig | None = None,
) -> CaseManifest:
    """Build a self-contained forensic case package with SHA-256 chain of custody."""
    out_dir = Path(output_dir)
    media_dir = out_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    cfg = redaction or RedactionConfig()
    resolved_case_id = (case_id or out_dir.name or "case_0001").strip()
    resolved_title = (title or f"Incident Case — {report.policy_name}").strip()
    created_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    if min_severity is not None:
        min_rank = SEVERITY_RANK[normalize_severity(min_severity)]
        selected_alerts = tuple(
            a for a in report.alerts if SEVERITY_RANK[a.severity] >= min_rank
        )
    else:
        selected_alerts = report.alerts

    severity_counts = dict.fromkeys(SEVERITY_RANK, 0)
    for alert in selected_alerts:
        if alert.severity in severity_counts:
            severity_counts[alert.severity] += 1

    media_artifacts: list[PackagedArtifact] = []
    for alert in selected_alerts:
        boxes = ()
        if cfg.mode != "none" and alert.evidence_snapshots and alert.run_dir:
            db_path = Path(alert.run_dir) / "intelligence.db"
            boxes = lookup_snapshot_boxes(
                db_path,
                camera_id=alert.camera_id,
                start_time=alert.start_time,
                end_time=alert.end_time,
                subject_track_id=alert.track_id,
            )

        for idx, snap_raw in enumerate(alert.evidence_snapshots, start=1):
            src = Path(snap_raw)
            if not src.is_file():
                continue
            rel = f"media/{_safe_filename(alert.alert_id)}_snap_{idx:02d}_{_safe_filename(src.name)}"
            dst = out_dir / rel
            src_hash = compute_file_sha256(src)
            applied, redacted_ids = redact_snapshot_file(
                src, dst, boxes, cfg, subject_track_id=alert.track_id
            )
            media_artifacts.append(
                PackagedArtifact(
                    relative_path=rel,
                    artifact_type="snapshot",
                    sha256=compute_file_sha256(dst),
                    byte_size=dst.stat().st_size,
                    alert_id=alert.alert_id,
                    run_id=alert.run_id,
                    camera_id=alert.camera_id,
                    source_path=src.as_posix(),
                    source_sha256=src_hash,
                    redaction_applied=applied,
                    redacted_box_count=len(redacted_ids),
                    redacted_track_ids=redacted_ids,
                )
            )

        for idx, clip_raw in enumerate(alert.evidence_clips, start=1):
            src = Path(clip_raw)
            if not src.is_file():
                continue
            rel = f"media/{_safe_filename(alert.alert_id)}_clip_{idx:02d}_{_safe_filename(src.name)}"
            dst = out_dir / rel
            src_hash = compute_file_sha256(src)
            shutil.copy2(src, dst)
            media_artifacts.append(
                PackagedArtifact(
                    relative_path=rel,
                    artifact_type="clip",
                    sha256=compute_file_sha256(dst),
                    byte_size=dst.stat().st_size,
                    alert_id=alert.alert_id,
                    run_id=alert.run_id,
                    camera_id=alert.camera_id,
                    source_path=src.as_posix(),
                    source_sha256=src_hash,
                )
            )

    alerts_csv_path = out_dir / "alerts.csv"
    _write_case_alerts_csv(alerts_csv_path, selected_alerts)

    dossier_path = out_dir / "case_dossier.md"
    dossier_md = generate_case_dossier_markdown(
        case_id=resolved_case_id,
        title=resolved_title,
        created_at=created_at,
        policy_id=report.policy_id,
        policy_name=report.policy_name,
        redaction=cfg,
        alerts=selected_alerts,
        severity_counts=severity_counts,
        media_artifacts=media_artifacts,
    )
    dossier_path.write_text(dossier_md, encoding="utf-8")

    all_artifacts: list[PackagedArtifact] = [
        *media_artifacts,
        PackagedArtifact(
            relative_path="alerts.csv",
            artifact_type="alerts_csv",
            sha256=compute_file_sha256(alerts_csv_path),
            byte_size=alerts_csv_path.stat().st_size,
        ),
        PackagedArtifact(
            relative_path="case_dossier.md",
            artifact_type="dossier_markdown",
            sha256=compute_file_sha256(dossier_path),
            byte_size=dossier_path.stat().st_size,
        ),
    ]

    manifest = CaseManifest(
        case_id=resolved_case_id,
        title=resolved_title,
        created_at=created_at,
        policy_id=report.policy_id,
        policy_name=report.policy_name,
        redaction=cfg,
        alert_count=len(selected_alerts),
        severity_counts=severity_counts,
        artifacts=tuple(all_artifacts),
        alerts=tuple(a.to_dict() for a in selected_alerts),
    )

    manifest_path = out_dir / "case_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8"
    )
    return manifest
