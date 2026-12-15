"""Managed artifact discovery for runs, batches, and forensic case packages."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from event_intelligence.cases.verify import verify_case_package
from event_intelligence.retention.types import ManagedArtifact


def compute_directory_size_bytes(directory: str | Path) -> int:
    """Compute total byte size of all regular files under ``directory``."""
    root = Path(directory)
    total = 0
    for item in root.rglob("*"):
        if item.is_file() and not item.is_symlink():
            try:
                total += item.stat().st_size
            except OSError:
                continue
    return total


def _classify_directory(path: Path) -> tuple[str, Path] | None:
    """Return ``(kind, marker_file)`` if ``path`` is a managed artifact directory."""
    case_marker = path / "case_manifest.json"
    if case_marker.is_file():
        return ("case", case_marker)
    batch_marker = path / "batch_report.json"
    if batch_marker.is_file():
        return ("batch", batch_marker)
    run_marker = path / "intelligence.db"
    if run_marker.is_file():
        return ("run", run_marker)
    return None


def _walk_managed_dirs(
    root: Path,
    seen: set[Path],
    discovered: list[tuple[str, Path, Path]],
) -> None:
    """Recursively collect managed artifact directories without descending into matches."""
    if not root.is_dir():
        return
    resolved = root.resolve()
    if resolved in seen:
        return

    classified = _classify_directory(resolved)
    if classified is not None:
        seen.add(resolved)
        kind, marker = classified
        discovered.append((kind, resolved, marker))
        return

    try:
        children = sorted(
            (p for p in resolved.iterdir() if p.is_dir() and not p.is_symlink()),
            key=lambda p: p.name.lower(),
        )
    except OSError:
        return

    for child in children:
        _walk_managed_dirs(child, seen, discovered)


def discover_managed_artifacts(
    roots: Sequence[str | Path],
    *,
    now: datetime | None = None,
    hold_markers: Mapping[str, str] | None = None,
    check_verified_cases: bool = True,
) -> tuple[ManagedArtifact, ...]:
    """Discover managed ``run``, ``batch``, and ``case`` directories under ``roots``."""
    reference_now = (now or datetime.now(UTC)).astimezone(UTC)
    seen: set[Path] = set()
    raw_dirs: list[tuple[str, Path, Path]] = []

    for root in roots:
        _walk_managed_dirs(Path(root), seen, raw_dirs)

    artifacts: list[ManagedArtifact] = []
    for kind, dir_path, marker_path in raw_dirs:
        marker_mtime = marker_path.stat().st_mtime
        modified_dt = datetime.fromtimestamp(marker_mtime, tz=UTC)
        age_seconds = max(0.0, (reference_now - modified_dt).total_seconds())
        age_days = age_seconds / 86400.0

        hold_filename = (
            hold_markers.get(kind, ".legal_hold") if hold_markers else ".legal_hold"
        )
        has_hold = (dir_path / hold_filename).exists()

        verified_case: bool | None = None
        if kind == "case" and check_verified_cases:
            verified_case = verify_case_package(dir_path).is_valid

        artifacts.append(
            ManagedArtifact(
                artifact_id=dir_path.name,
                kind=kind,
                path=dir_path.as_posix(),
                size_bytes=compute_directory_size_bytes(dir_path),
                modified_at=modified_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                age_days=age_days,
                has_legal_hold=has_hold,
                verified_case=verified_case,
            )
        )

    artifacts.sort(key=lambda a: (a.kind, a.age_days, a.artifact_id, a.path))
    return tuple(artifacts)
