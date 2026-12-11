"""Domain types for forensic alert case packaging, redaction, and verification."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

VALID_REDACTION_MODES: frozenset[str] = frozenset({"none", "bystanders", "all"})
VALID_REDACTION_METHODS: frozenset[str] = frozenset({"blur", "pixelate"})


def normalize_redaction_mode(value: str) -> str:
    """Validate and normalize a visual redaction mode."""
    cleaned = str(value).strip().lower()
    if cleaned not in VALID_REDACTION_MODES:
        raise ValueError(
            f"redaction mode must be one of {sorted(VALID_REDACTION_MODES)}, got {value!r}"
        )
    return cleaned


def normalize_redaction_method(value: str) -> str:
    """Validate and normalize a visual redaction method."""
    cleaned = str(value).strip().lower()
    if cleaned not in VALID_REDACTION_METHODS:
        raise ValueError(
            f"redaction method must be one of {sorted(VALID_REDACTION_METHODS)}, got {value!r}"
        )
    return cleaned


@dataclass(frozen=True, slots=True)
class RedactionConfig:
    """Configuration for OpenCV visual privacy redaction on packaged snapshots."""

    mode: str = "none"
    method: str = "blur"
    kernel_size: int = 31
    pixel_block_size: int = 12
    padding_px: int = 4

    def __post_init__(self) -> None:
        normalize_redaction_mode(self.mode)
        normalize_redaction_method(self.method)
        if self.kernel_size < 3 or self.kernel_size % 2 == 0:
            raise ValueError("kernel_size must be an odd integer >= 3")
        if self.pixel_block_size < 2:
            raise ValueError("pixel_block_size must be >= 2")
        if self.padding_px < 0:
            raise ValueError("padding_px must be >= 0")

    def to_dict(self) -> dict[str, Any]:
        """Serialize redaction config to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BoundingBox:
    """Tracked person bounding box in pixel coordinates for redaction."""

    track_id: int
    x1: float
    y1: float
    x2: float
    y2: float

    def to_dict(self) -> dict[str, Any]:
        """Serialize bounding box to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PackagedArtifact:
    """Single file packaged inside a forensic case bundle with SHA-256 provenance."""

    relative_path: str
    artifact_type: str
    sha256: str
    byte_size: int
    alert_id: str = ""
    run_id: str = ""
    camera_id: str = ""
    source_path: str = ""
    source_sha256: str = ""
    redaction_applied: bool = False
    redacted_box_count: int = 0
    redacted_track_ids: tuple[int, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize packaged artifact metadata to a JSON-compatible dictionary."""
        return {
            "relative_path": self.relative_path,
            "artifact_type": self.artifact_type,
            "sha256": self.sha256,
            "byte_size": self.byte_size,
            "alert_id": self.alert_id,
            "run_id": self.run_id,
            "camera_id": self.camera_id,
            "source_path": self.source_path,
            "source_sha256": self.source_sha256,
            "redaction_applied": self.redaction_applied,
            "redacted_box_count": self.redacted_box_count,
            "redacted_track_ids": list(self.redacted_track_ids),
        }


@dataclass(frozen=True, slots=True)
class CaseManifest:
    """Self-contained forensic case manifest with redaction and chain-of-custody metadata."""

    case_id: str
    title: str
    created_at: str
    policy_id: str
    policy_name: str
    redaction: RedactionConfig
    alert_count: int
    severity_counts: dict[str, int]
    artifacts: tuple[PackagedArtifact, ...] = ()
    alerts: tuple[dict[str, Any], ...] = ()

    @property
    def redacted_snapshot_count(self) -> int:
        """Number of packaged snapshots that had visual redaction applied."""
        return sum(
            1
            for a in self.artifacts
            if a.artifact_type == "snapshot" and a.redaction_applied
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize case manifest to a JSON-compatible dictionary."""
        return {
            "schema_version": 1,
            "case_id": self.case_id,
            "title": self.title,
            "created_at": self.created_at,
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "redaction": self.redaction.to_dict(),
            "alert_count": self.alert_count,
            "redacted_snapshot_count": self.redacted_snapshot_count,
            "severity_counts": dict(self.severity_counts),
            "artifacts": [a.to_dict() for a in self.artifacts],
            "alerts": list(self.alerts),
        }


@dataclass(frozen=True, slots=True)
class VerificationFinding:
    """Single chain-of-custody verification failure or warning."""

    code: str
    relative_path: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class CaseVerificationReport:
    """Result of verifying a forensic case package against its SHA-256 manifest."""

    case_dir: str
    case_id: str
    checked_files: int
    passed_files: int
    findings: tuple[VerificationFinding, ...] = ()

    @property
    def is_valid(self) -> bool:
        """True when zero integrity findings were recorded."""
        return len(self.findings) == 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize verification report to a JSON-compatible dictionary."""
        return {
            "case_dir": self.case_dir,
            "case_id": self.case_id,
            "is_valid": self.is_valid,
            "checked_files": self.checked_files,
            "passed_files": self.passed_files,
            "findings": [f.to_dict() for f in self.findings],
        }
