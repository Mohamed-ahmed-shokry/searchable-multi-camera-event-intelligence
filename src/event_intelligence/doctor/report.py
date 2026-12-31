"""Text/Markdown renderers and JSON/Markdown exporters for doctor reports."""

from __future__ import annotations

import json
from pathlib import Path

from event_intelligence.doctor.types import DoctorReport


def format_doctor_text(report: DoctorReport) -> str:
    """Format a ``DoctorReport`` as concise human-readable terminal text."""
    lines = [
        f"event-intelligence doctor — {report.overall_status.upper()}",
        f"Python: {report.python_version} | Platform: {report.platform}",
        (
            f"Checks: {len(report.checks)} total "
            f"(ok={report.ok_count}, warn={report.warn_count}, "
            f"error={report.error_count}, skip={report.skip_count})"
        ),
        "",
    ]
    for check in report.checks:
        tag = check.status.upper()
        lines.append(f"[{tag:<5}] {check.category:<12} {check.name}: {check.summary}")
    return "\n".join(lines)


def generate_doctor_markdown(report: DoctorReport) -> str:
    """Render a ``DoctorReport`` as a self-contained Markdown report."""
    lines = [
        "# Event Intelligence Doctor Report",
        "",
        f"- **Generated at:** `{report.generated_at}`",
        f"- **Overall status:** **{report.overall_status.upper()}**",
        f"- **Python:** `{report.python_version}`",
        f"- **Platform:** `{report.platform}`",
        (
            f"- **Summary:** {len(report.checks)} checks "
            f"(ok: {report.ok_count}, warn: {report.warn_count}, "
            f"error: {report.error_count}, skip: {report.skip_count})"
        ),
        "",
        "| Status | Category | Check | Summary |",
        "| --- | --- | --- | --- |",
    ]
    for check in report.checks:
        lines.append(
            f"| `{check.status.upper()}` | `{check.category}` | "
            f"`{check.name}` | {check.summary} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_doctor_artifacts(
    report: DoctorReport,
    output_dir: str | Path,
) -> dict[str, Path]:
    """Write ``doctor.json`` and ``doctor.md`` into ``output_dir``."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "doctor.json"
    json_path.write_text(
        json.dumps(report.to_dict(), indent=2) + "\n",
        encoding="utf-8",
    )

    md_path = out / "doctor.md"
    md_path.write_text(generate_doctor_markdown(report), encoding="utf-8")

    return {"json": json_path, "markdown": md_path}
