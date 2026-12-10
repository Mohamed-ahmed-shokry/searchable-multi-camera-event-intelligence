"""Forensic case packager with SHA-256 chain-of-custody and visual redaction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from event_intelligence.alerts.types import (
    AlertEvaluationReport,
    AlertRecord,
    RuleEvaluationSummary,
    normalize_severity,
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
