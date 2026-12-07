"""Alert policy evaluation engine with stateful cooldown coalescing."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from event_intelligence.alerts.types import (
    SEVERITY_RANK,
    AlertEvaluationReport,
    AlertPolicy,
    AlertRecord,
    AlertRule,
    RuleEvaluationSummary,
    normalize_severity,
)
from event_intelligence.catalog.discovery import _normalize_roots, discover_run_dirs
from event_intelligence.catalog.search import (
    search_catalog_events,
    search_catalog_insights,
    search_catalog_journeys,
)


@dataclass(frozen=True, slots=True)
class _RawRuleMatch:
    """Normalized single-source match prior to cooldown coalescing."""

    run_id: str
    run_dir: str
    camera_id: str
    zone_id: str
    track_id: int | None
    start_time: float
    end_time: float
    source_id: str
    summary: str
    snapshot_path: str = ""
    clip_path: str = ""


def _dedupe_nonempty(values: list[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in values:
        cleaned = item.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            ordered.append(cleaned)
    return tuple(ordered)


def _coalesce_matches_with_cooldown(
    rule: AlertRule,
    matches: list[_RawRuleMatch],
    *,
    alert_counter_start: int = 1,
) -> tuple[list[AlertRecord], int]:
    """Coalesce repeated rule matches within ``rule.cooldown_seconds`` per entity key.

    Groups matches by ``(run_id, camera_id, zone_id, track_id)``, merges hits
    whose ``start_time`` falls within ``cooldown_seconds`` of the active cluster's
    ``end_time``, and emits one ``AlertRecord`` per cluster meeting ``rule.min_count``.
    Returns ``(emitted_alerts, suppressed_match_count)``.
    """
    if not matches:
        return [], 0

    grouped: dict[tuple[str, str, str, int | None], list[_RawRuleMatch]] = defaultdict(
        list
    )
    for match in matches:
        key = (match.run_id, match.camera_id, match.zone_id, match.track_id)
        grouped[key].append(match)

    clusters: list[list[_RawRuleMatch]] = []
    for key in sorted(
        grouped,
        key=lambda k: (k[0], k[1], k[2], -1 if k[3] is None else k[3]),
    ):
        ordered = sorted(
            grouped[key], key=lambda m: (m.start_time, m.end_time, m.source_id)
        )
        current: list[_RawRuleMatch] = [ordered[0]]
        current_end = ordered[0].end_time
        for item in ordered[1:]:
            if (
                rule.cooldown_seconds > 0.0
                and item.start_time <= current_end + rule.cooldown_seconds
            ):
                current.append(item)
                current_end = max(current_end, item.end_time)
            else:
                clusters.append(current)
                current = [item]
                current_end = item.end_time
        clusters.append(current)

    clusters.sort(key=lambda c: (c[0].start_time, c[0].run_id, c[0].source_id))

    emitted: list[AlertRecord] = []
    suppressed = 0
    next_id = alert_counter_start

    for cluster in clusters:
        if len(cluster) < rule.min_count:
            suppressed += len(cluster)
            continue
        suppressed += len(cluster) - 1
        first = cluster[0]
        end_time = max(item.end_time for item in cluster)
        source_ids = _dedupe_nonempty([item.source_id for item in cluster])
        snapshots = _dedupe_nonempty([item.snapshot_path for item in cluster])
        clips = _dedupe_nonempty([item.clip_path for item in cluster])
        summary = (
            first.summary
            if len(cluster) == 1
            else f"{first.summary} (+{len(cluster) - 1} coalesced within {rule.cooldown_seconds:.1f}s cooldown)"
        )
        emitted.append(
            AlertRecord(
                alert_id=f"al_{next_id:04d}",
                rule_id=rule.rule_id,
                rule_name=rule.name,
                rule_kind=rule.kind,
                severity=rule.severity,
                run_id=first.run_id,
                run_dir=first.run_dir,
                camera_id=first.camera_id,
                zone_id=first.zone_id,
                track_id=first.track_id,
                start_time=first.start_time,
                end_time=end_time,
                hit_count=len(cluster),
                summary=summary,
                source_ids=source_ids,
                evidence_snapshots=snapshots,
                evidence_clips=clips,
            )
        )
        next_id += 1

    return emitted, suppressed


def _effective_run_filter(
    rule_filter: str | None, global_filter: str | None
) -> str | None:
    return rule_filter or global_filter


def _evaluate_event_rule(
    rule: AlertRule,
    roots: Sequence[Path],
    *,
    run_id_filter: str | None = None,
    recursive: bool = True,
) -> list[_RawRuleMatch]:
    """Evaluate a declarative ``event`` rule across discovered runs."""
    report = search_catalog_events(
        roots,
        event_type=rule.event_type,
        zone_id=rule.zone_id,
        camera_id=rule.camera_id,
        min_duration=rule.min_duration,
        run_id_filter=_effective_run_filter(rule.run_id_filter, run_id_filter),
        recursive=recursive,
    )
    matches: list[_RawRuleMatch] = []
    for hit in report.events:
        if (
            rule.run_id_filter
            and run_id_filter
            and run_id_filter.lower() not in hit.run_id.lower()
        ):
            continue
        summary = (
            f"{hit.event_type} in zone '{hit.zone_id}' "
            f"(track {hit.track_id}, {hit.duration_seconds:.2f}s)"
        )
        matches.append(
            _RawRuleMatch(
                run_id=hit.run_id,
                run_dir=hit.run_dir,
                camera_id=hit.camera_id,
                zone_id=hit.zone_id,
                track_id=hit.track_id,
                start_time=hit.start_time,
                end_time=hit.end_time,
                source_id=hit.event_id,
                summary=summary,
                snapshot_path=hit.resolved_snapshot_path,
                clip_path=hit.resolved_clip_path,
            )
        )
    return matches


def _evaluate_insight_rule(
    rule: AlertRule,
    roots: Sequence[Path],
    *,
    run_id_filter: str | None = None,
    recursive: bool = True,
) -> list[_RawRuleMatch]:
    """Evaluate a declarative ``insight`` rule across discovered runs."""
    report = search_catalog_insights(
        roots,
        insight_type=rule.insight_type,
        zone_id=rule.zone_id,
        camera_id=rule.camera_id,
        run_id_filter=_effective_run_filter(rule.run_id_filter, run_id_filter),
        recursive=recursive,
    )
    min_rank = (
        SEVERITY_RANK[rule.min_insight_severity]
        if rule.min_insight_severity is not None
        else None
    )
    matches: list[_RawRuleMatch] = []
    for hit in report.insights:
        if (
            rule.run_id_filter
            and run_id_filter
            and run_id_filter.lower() not in hit.run_id.lower()
        ):
            continue
        if rule.min_duration is not None and hit.duration < rule.min_duration:
            continue
        hit_rank = SEVERITY_RANK.get(hit.severity.lower(), -1)
        if min_rank is not None and hit_rank < min_rank:
            continue
        summary = (
            hit.description.strip()
            or f"{hit.insight_type} ({hit.severity}) in zone '{hit.zone_id or '-'}'"
        )
        matches.append(
            _RawRuleMatch(
                run_id=hit.run_id,
                run_dir=hit.run_dir,
                camera_id=hit.camera_id,
                zone_id=hit.zone_id,
                track_id=hit.track_id,
                start_time=hit.start_time,
                end_time=hit.end_time,
                source_id=hit.insight_id,
                summary=summary,
            )
        )
    return matches


def _evaluate_journey_rule(
    rule: AlertRule,
    roots: Sequence[Path],
    *,
    run_id_filter: str | None = None,
    recursive: bool = True,
) -> list[_RawRuleMatch]:
    """Evaluate a declarative cross-camera ``journey`` rule across discovered runs."""
    report = search_catalog_journeys(
        roots,
        camera_id=rule.camera_id,
        min_hops=rule.min_hops,
        min_confidence=rule.min_confidence,
        run_id_filter=_effective_run_filter(rule.run_id_filter, run_id_filter),
        recursive=recursive,
    )
    matches: list[_RawRuleMatch] = []
    for hit in report.journeys:
        if (
            rule.run_id_filter
            and run_id_filter
            and run_id_filter.lower() not in hit.run_id.lower()
        ):
            continue
        if (
            rule.min_duration is not None
            and hit.total_duration_seconds < rule.min_duration
        ):
            continue
        cam_chain = " -> ".join(hit.cameras) if hit.cameras else "unknown"
        summary = (
            f"Cross-camera journey {hit.journey_id}: {cam_chain} "
            f"({hit.hop_count} hops, {hit.total_duration_seconds:.2f}s, "
            f"conf={hit.mean_confidence:.2f})"
        )
        matches.append(
            _RawRuleMatch(
                run_id=hit.run_id,
                run_dir=hit.run_dir,
                camera_id=cam_chain,
                zone_id="",
                track_id=None,
                start_time=hit.start_time,
                end_time=hit.end_time,
                source_id=hit.journey_id,
                summary=summary,
            )
        )
    return matches


def _collect_analytics_files(run_dir: Path) -> list[tuple[str, Path]]:
    """Return ``(camera_id, analytics_summary.json path)`` pairs for a run."""
    results: list[tuple[str, Path]] = []
    cam_root = run_dir / "cameras"
    if cam_root.is_dir():
        for cam_dir in sorted(cam_root.iterdir()):
            candidate = cam_dir / "analytics_summary.json"
            if cam_dir.is_dir() and candidate.is_file():
                results.append((cam_dir.name, candidate))
    if not results:
        top_level = run_dir / "analytics_summary.json"
        if top_level.is_file():
            results.append(("default", top_level))
    return results


def _evaluate_zone_occupancy_rule(
    rule: AlertRule,
    roots: Sequence[Path],
    *,
    run_id_filter: str | None = None,
    recursive: bool = True,
) -> list[_RawRuleMatch]:
    """Evaluate a declarative ``zone_occupancy`` rule against ``analytics_summary.json``."""
    run_dirs = discover_run_dirs(roots, recursive=recursive)
    matches: list[_RawRuleMatch] = []

    for run_dir in run_dirs:
        run_id = run_dir.name
        if run_id_filter and run_id_filter.lower() not in run_id.lower():
            continue
        if rule.run_id_filter and rule.run_id_filter.lower() not in run_id.lower():
            continue

        for cam_id, analytics_path in _collect_analytics_files(run_dir):
            if rule.camera_id and cam_id != rule.camera_id:
                continue
            try:
                payload = json.loads(analytics_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue

            zone_rows = payload.get("zone_counts", [])
            if not isinstance(zone_rows, list):
                continue
            for row in zone_rows:
                if not isinstance(row, dict):
                    continue
                zid = str(row.get("zone_id", "")).strip()
                if not zid:
                    continue
                if rule.zone_id and zid != rule.zone_id:
                    continue
                peak_occ = int(row.get("peak_occupancy", 0))
                total_dwell = float(row.get("total_dwell_seconds", 0.0))

                if (
                    rule.min_peak_occupancy is not None
                    and peak_occ < rule.min_peak_occupancy
                ):
                    continue
                if (
                    rule.min_total_dwell_seconds is not None
                    and total_dwell < rule.min_total_dwell_seconds
                ):
                    continue

                summary = (
                    f"Zone '{zid}' occupancy/dwell threshold breached "
                    f"(peak_occupancy={peak_occ}, total_dwell={total_dwell:.2f}s)"
                )
                matches.append(
                    _RawRuleMatch(
                        run_id=run_id,
                        run_dir=run_dir.as_posix(),
                        camera_id=cam_id,
                        zone_id=zid,
                        track_id=None,
                        start_time=0.0,
                        end_time=total_dwell,
                        source_id=f"{cam_id}:{zid}",
                        summary=summary,
                    )
                )
    return matches


def evaluate_alert_policy(
    policy: AlertPolicy,
    roots: Sequence[str | Path] | str | Path,
    *,
    run_id_filter: str | None = None,
    min_severity: str | None = None,
    recursive: bool = True,
) -> AlertEvaluationReport:
    """Evaluate all rules in ``policy`` against discovered pipeline runs.

    Returns a deterministic ``AlertEvaluationReport`` ordered by descending
    severity, ascending start time, run_id, and rule_id.
    """
    normalized_roots = _normalize_roots(roots)
    discovered = discover_run_dirs(normalized_roots, recursive=recursive)
    if run_id_filter:
        scanned_runs = sum(
            1 for d in discovered if run_id_filter.lower() in d.name.lower()
        )
    else:
        scanned_runs = len(discovered)

    min_rank = (
        SEVERITY_RANK[normalize_severity(min_severity)]
        if min_severity is not None
        else None
    )

    all_alerts: list[AlertRecord] = []
    summaries: list[RuleEvaluationSummary] = []
    next_alert_num = 1

    for rule in policy.rules:
        if not rule.enabled:
            summaries.append(
                RuleEvaluationSummary(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    rule_kind=rule.kind,
                    severity=rule.severity,
                    enabled=False,
                    raw_matches=0,
                    emitted_alerts=0,
                    suppressed_matches=0,
                )
            )
            continue

        if min_rank is not None and SEVERITY_RANK[rule.severity] < min_rank:
            summaries.append(
                RuleEvaluationSummary(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    rule_kind=rule.kind,
                    severity=rule.severity,
                    enabled=True,
                    raw_matches=0,
                    emitted_alerts=0,
                    suppressed_matches=0,
                )
            )
            continue

        if rule.kind == "event":
            raw_matches = _evaluate_event_rule(
                rule,
                normalized_roots,
                run_id_filter=run_id_filter,
                recursive=recursive,
            )
        elif rule.kind == "insight":
            raw_matches = _evaluate_insight_rule(
                rule,
                normalized_roots,
                run_id_filter=run_id_filter,
                recursive=recursive,
            )
        elif rule.kind == "journey":
            raw_matches = _evaluate_journey_rule(
                rule,
                normalized_roots,
                run_id_filter=run_id_filter,
                recursive=recursive,
            )
        elif rule.kind == "zone_occupancy":
            raw_matches = _evaluate_zone_occupancy_rule(
                rule,
                normalized_roots,
                run_id_filter=run_id_filter,
                recursive=recursive,
            )
        else:
            raw_matches = []

        emitted, suppressed = _coalesce_matches_with_cooldown(
            rule, raw_matches, alert_counter_start=next_alert_num
        )
        next_alert_num += len(emitted)
        all_alerts.extend(emitted)
        summaries.append(
            RuleEvaluationSummary(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                rule_kind=rule.kind,
                severity=rule.severity,
                enabled=True,
                raw_matches=len(raw_matches),
                emitted_alerts=len(emitted),
                suppressed_matches=suppressed,
            )
        )

    all_alerts.sort(
        key=lambda a: (
            -SEVERITY_RANK[a.severity],
            a.start_time,
            a.run_id,
            a.rule_id,
            a.alert_id,
        )
    )

    return AlertEvaluationReport(
        policy_id=policy.policy_id,
        policy_name=policy.name,
        roots=tuple(p.as_posix() for p in normalized_roots),
        scanned_runs=scanned_runs,
        alerts=tuple(all_alerts),
        rule_summaries=tuple(summaries),
    )
