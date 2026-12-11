"""Forensic alert case packaging, visual privacy redaction, and SHA-256 verification."""

from __future__ import annotations

from event_intelligence.cases.packager import (
    build_case_package,
    compute_file_sha256,
    load_alert_report_from_json,
)
from event_intelligence.cases.redaction import (
    clamp_box,
    lookup_snapshot_boxes,
    redact_image_regions,
    redact_snapshot_file,
)
from event_intelligence.cases.report import generate_case_dossier_markdown
from event_intelligence.cases.types import (
    VALID_REDACTION_METHODS,
    VALID_REDACTION_MODES,
    BoundingBox,
    CaseManifest,
    CaseVerificationReport,
    PackagedArtifact,
    RedactionConfig,
    VerificationFinding,
    normalize_redaction_method,
    normalize_redaction_mode,
)
from event_intelligence.cases.verify import verify_case_package

__all__ = [
    "VALID_REDACTION_METHODS",
    "VALID_REDACTION_MODES",
    "BoundingBox",
    "CaseManifest",
    "CaseVerificationReport",
    "PackagedArtifact",
    "RedactionConfig",
    "VerificationFinding",
    "build_case_package",
    "clamp_box",
    "compute_file_sha256",
    "generate_case_dossier_markdown",
    "load_alert_report_from_json",
    "lookup_snapshot_boxes",
    "normalize_redaction_method",
    "normalize_redaction_mode",
    "redact_image_regions",
    "redact_snapshot_file",
    "verify_case_package",
]
