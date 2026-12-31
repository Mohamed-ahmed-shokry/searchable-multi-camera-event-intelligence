"""Domain types for environment, configuration, and readiness diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

VALID_CHECK_STATUSES: tuple[str, ...] = ("ok", "warn", "error", "skip")


@dataclass(frozen=True)
class DoctorCheck:
    """Single readiness diagnostic check result."""

    name: str
    category: str
    status: str
    summary: str
    detail: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        normalized = self.status.strip().lower()
        if normalized not in VALID_CHECK_STATUSES:
            raise ValueError(
                f"Unsupported check status {self.status!r}; "
                f"expected one of {VALID_CHECK_STATUSES}"
            )
        object.__setattr__(self, "status", normalized)

    def to_dict(self) -> dict[str, Any]:
        """Serialize check result to a JSON-compatible dictionary."""
        return {
            "name": self.name,
            "category": self.category,
            "status": self.status,
            "summary": self.summary,
            "detail": dict(self.detail),
        }


@dataclass(frozen=True)
class DoctorReport:
    """Aggregated result of a ``event-intelligence doctor`` run."""

    generated_at: str
    python_version: str
    platform: str
    checks: tuple[DoctorCheck, ...] = ()

    @property
    def ok_count(self) -> int:
        return sum(1 for check in self.checks if check.status == "ok")

    @property
    def warn_count(self) -> int:
        return sum(1 for check in self.checks if check.status == "warn")

    @property
    def error_count(self) -> int:
        return sum(1 for check in self.checks if check.status == "error")

    @property
    def skip_count(self) -> int:
        return sum(1 for check in self.checks if check.status == "skip")

    @property
    def has_errors(self) -> bool:
        return self.error_count > 0

    @property
    def overall_status(self) -> str:
        if self.error_count > 0:
            return "error"
        if self.warn_count > 0:
            return "warn"
        return "ok"

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to a deterministic JSON-compatible dictionary."""
        return {
            "generated_at": self.generated_at,
            "python_version": self.python_version,
            "platform": self.platform,
            "overall_status": self.overall_status,
            "has_errors": self.has_errors,
            "counts": {
                "total": len(self.checks),
                "ok": self.ok_count,
                "warn": self.warn_count,
                "error": self.error_count,
                "skip": self.skip_count,
            },
            "checks": [check.to_dict() for check in self.checks],
        }
