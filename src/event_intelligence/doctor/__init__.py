"""Environment, configuration, and artifact readiness diagnostics (Phase 11w)."""

from __future__ import annotations

from event_intelligence.doctor.checks import (
    CORE_DEPENDENCIES,
    OPTIONAL_DETECTION_EXTRAS,
    check_artifact_roots,
    check_configs_directory,
    check_core_dependencies,
    check_optional_detection_extras,
    check_python_runtime,
    run_doctor_checks,
)
from event_intelligence.doctor.report import (
    format_doctor_text,
    generate_doctor_markdown,
    write_doctor_artifacts,
)
from event_intelligence.doctor.types import (
    VALID_CHECK_STATUSES,
    DoctorCheck,
    DoctorReport,
)

__all__ = [
    "CORE_DEPENDENCIES",
    "OPTIONAL_DETECTION_EXTRAS",
    "VALID_CHECK_STATUSES",
    "DoctorCheck",
    "DoctorReport",
    "check_artifact_roots",
    "check_configs_directory",
    "check_core_dependencies",
    "check_optional_detection_extras",
    "check_python_runtime",
    "format_doctor_text",
    "generate_doctor_markdown",
    "run_doctor_checks",
    "write_doctor_artifacts",
]
