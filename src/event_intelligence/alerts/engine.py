"""Alert policy evaluation engine with stateful cooldown coalescing."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from event_intelligence.alerts.types import AlertRecord, AlertRule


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
