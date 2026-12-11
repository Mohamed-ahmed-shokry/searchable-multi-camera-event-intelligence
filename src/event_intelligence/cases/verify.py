"""Chain-of-custody manifest and SHA-256 integrity verification for case packages."""

from __future__ import annotations

import json
from pathlib import Path

from event_intelligence.cases.packager import compute_file_sha256
from event_intelligence.cases.types import CaseVerificationReport, VerificationFinding


def verify_case_package(case_dir: str | Path) -> CaseVerificationReport:
    """Verify every artifact listed in ``case_manifest.json`` for size and SHA-256 match."""
    root = Path(case_dir).resolve()
    manifest_path = root / "case_manifest.json"
    findings: list[VerificationFinding] = []

    if not manifest_path.is_file():
        findings.append(
            VerificationFinding(
                code="manifest_missing",
                relative_path="case_manifest.json",
                message=f"Manifest not found: {manifest_path}",
            )
        )
        return CaseVerificationReport(
            case_dir=root.as_posix(),
            case_id="",
            checked_files=0,
            passed_files=0,
            findings=tuple(findings),
        )

    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        findings.append(
            VerificationFinding(
                code="manifest_error",
                relative_path="case_manifest.json",
                message=f"Failed to parse case_manifest.json: {exc}",
            )
        )
        return CaseVerificationReport(
            case_dir=root.as_posix(),
            case_id="",
            checked_files=0,
            passed_files=0,
            findings=tuple(findings),
        )

    if not isinstance(raw, dict) or not isinstance(raw.get("artifacts"), list):
        findings.append(
            VerificationFinding(
                code="manifest_error",
                relative_path="case_manifest.json",
                message="Manifest must be a JSON object with an 'artifacts' list",
            )
        )
        return CaseVerificationReport(
            case_dir=root.as_posix(),
            case_id=str(raw.get("case_id", "")) if isinstance(raw, dict) else "",
            checked_files=0,
            passed_files=0,
            findings=tuple(findings),
        )

    case_id = str(raw.get("case_id", ""))
    checked = 0
    passed = 0

    for item in raw["artifacts"]:
        if not isinstance(item, dict):
            findings.append(
                VerificationFinding(
                    code="manifest_error",
                    relative_path="",
                    message="Artifact entry must be an object",
                )
            )
            continue

        rel = str(item.get("relative_path", "")).strip()
        expected_sha = str(item.get("sha256", "")).strip().lower()
        expected_size = item.get("byte_size")
        checked += 1

        if not rel or not expected_sha:
            findings.append(
                VerificationFinding(
                    code="manifest_error",
                    relative_path=rel,
                    message="Artifact entry missing relative_path or sha256",
                )
            )
            continue

        target = (root / rel).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            findings.append(
                VerificationFinding(
                    code="invalid_path",
                    relative_path=rel,
                    message="Artifact path escapes case directory",
                )
            )
            continue

        if not target.is_file():
            findings.append(
                VerificationFinding(
                    code="missing_file",
                    relative_path=rel,
                    message=f"Packaged file is missing: {rel}",
                )
            )
            continue

        actual_size = target.stat().st_size
        size_ok = True
        if expected_size is not None and actual_size != int(expected_size):
            size_ok = False
            findings.append(
                VerificationFinding(
                    code="size_mismatch",
                    relative_path=rel,
                    message=f"Expected {expected_size} bytes, found {actual_size} bytes",
                )
            )

        actual_sha = compute_file_sha256(target)
        if actual_sha != expected_sha:
            findings.append(
                VerificationFinding(
                    code="sha256_mismatch",
                    relative_path=rel,
                    message=f"Expected SHA-256 {expected_sha}, found {actual_sha}",
                )
            )
            continue

        if size_ok:
            passed += 1

    return CaseVerificationReport(
        case_dir=root.as_posix(),
        case_id=case_id,
        checked_files=checked,
        passed_files=passed,
        findings=tuple(findings),
    )
