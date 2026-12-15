"""Deterministic retention policy evaluator and safe artifact pruner."""

from __future__ import annotations

import shutil
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from event_intelligence.retention.discovery import discover_managed_artifacts
from event_intelligence.retention.types import (
    ManagedArtifact,
    RetentionDecision,
    RetentionPolicy,
    RetentionReport,
    RetentionRule,
)

_BYTES_PER_MB = 1024.0 * 1024.0


def _evaluate_kind_group(
    artifacts: list[ManagedArtifact],
    rule: RetentionRule | None,
) -> list[RetentionDecision]:
    """Evaluate retention decisions for all artifacts of a single kind."""
    if rule is None or not rule.enabled:
        return [
            RetentionDecision(
                artifact_id=a.artifact_id,
                kind=a.kind,
                path=a.path,
                decision="keep",
                reasons=("no_active_rule",),
                size_bytes=a.size_bytes,
                age_days=a.age_days,
            )
            for a in artifacts
        ]

    # Newest first
    ordered = sorted(artifacts, key=lambda a: (a.age_days, a.artifact_id, a.path))
    state: dict[str, tuple[str, list[str], bool]] = {}
    non_held: list[ManagedArtifact] = []

    for art in ordered:
        hold_reasons: list[str] = []
        if art.has_legal_hold:
            hold_reasons.append("legal_hold_marker")
        if (
            art.kind == "case"
            and rule.protect_verified_cases
            and art.verified_case is True
        ):
            hold_reasons.append("verified_forensic_case")
        if hold_reasons:
            state[art.path] = ("hold", hold_reasons, True)
        else:
            non_held.append(art)

    for idx, art in enumerate(non_held):
        if idx < rule.keep_latest:
            state[art.path] = ("keep", ["within_keep_latest"], True)
        elif rule.max_age_days is not None and art.age_days > rule.max_age_days:
            state[art.path] = ("prune", ["exceeds_max_age_days"], False)
        else:
            state[art.path] = ("keep", ["within_retention_window"], False)

    if rule.max_total_mb is not None:
        quota_bytes = int(rule.max_total_mb * _BYTES_PER_MB)
        current_bytes = sum(
            a.size_bytes for a in ordered if state[a.path][0] in ("keep", "hold")
        )
        # Prune oldest non-protected "keep" entries until within quota
        for art in reversed(non_held):
            if current_bytes <= quota_bytes:
                break
            decision, _, protected = state[art.path]
            if decision == "keep" and not protected:
                state[art.path] = ("prune", ["exceeds_max_total_mb"], False)
                current_bytes -= art.size_bytes

    return [
        RetentionDecision(
            artifact_id=art.artifact_id,
            kind=art.kind,
            path=art.path,
            decision=state[art.path][0],
            reasons=tuple(state[art.path][1]),
            size_bytes=art.size_bytes,
            age_days=art.age_days,
        )
        for art in ordered
    ]


def evaluate_retention_policy(
    policy: RetentionPolicy,
    roots: Sequence[str | Path],
    *,
    dry_run: bool = True,
    apply_delete: bool = False,
    now: datetime | None = None,
) -> RetentionReport:
    """Evaluate a retention policy across ``roots`` and optionally delete pruned dirs.

    Actual filesystem deletion happens **only** when ``apply_delete=True`` and
    ``dry_run=False``.
    """
    reference_now = (now or datetime.now(UTC)).astimezone(UTC)
    hold_markers = {r.kind: r.hold_marker_filename for r in policy.rules}
    case_rule = policy.rule_for("case")
    check_cases = case_rule.protect_verified_cases if case_rule is not None else True

    discovered = discover_managed_artifacts(
        roots,
        now=reference_now,
        hold_markers=hold_markers,
        check_verified_cases=check_cases,
    )

    by_kind: dict[str, list[ManagedArtifact]] = {}
    for art in discovered:
        by_kind.setdefault(art.kind, []).append(art)

    decisions: list[RetentionDecision] = []
    for kind in ("run", "batch", "case"):
        group = by_kind.get(kind, [])
        if not group:
            continue
        decisions.extend(_evaluate_kind_group(group, policy.rule_for(kind)))

    effective_dry_run = dry_run or not apply_delete
    final_decisions: list[RetentionDecision] = []
    for dec in decisions:
        if dec.decision == "prune" and not effective_dry_run:
            try:
                shutil.rmtree(Path(dec.path))
                final_decisions.append(
                    RetentionDecision(
                        artifact_id=dec.artifact_id,
                        kind=dec.kind,
                        path=dec.path,
                        decision=dec.decision,
                        reasons=dec.reasons,
                        size_bytes=dec.size_bytes,
                        age_days=dec.age_days,
                        deleted=True,
                    )
                )
            except OSError as exc:
                final_decisions.append(
                    RetentionDecision(
                        artifact_id=dec.artifact_id,
                        kind=dec.kind,
                        path=dec.path,
                        decision=dec.decision,
                        reasons=dec.reasons,
                        size_bytes=dec.size_bytes,
                        age_days=dec.age_days,
                        deleted=False,
                        error=str(exc),
                    )
                )
        else:
            final_decisions.append(dec)

    return RetentionReport(
        policy_id=policy.policy_id,
        policy_name=policy.name,
        dry_run=effective_dry_run,
        evaluated_at=reference_now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        roots=tuple(Path(r).as_posix() for r in roots),
        decisions=tuple(final_decisions),
    )
