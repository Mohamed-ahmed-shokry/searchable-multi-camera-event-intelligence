"""Run discovery and catalog index construction across pipeline output directories."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path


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
            if run_dir not in seen:
                seen.add(run_dir)
                found.append(run_dir)

    found.sort(key=lambda p: (p.name.lower(), p.as_posix().lower()))
    return found
