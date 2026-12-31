"""Readiness diagnostic checks for runtime, dependencies, configs, and artifacts."""

from __future__ import annotations

import importlib
import importlib.metadata
import platform
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

import yaml

from event_intelligence.alerts import load_alert_policy
from event_intelligence.batch import load_batch_manifest
from event_intelligence.compare import load_regression_policy
from event_intelligence.doctor.types import DoctorCheck, DoctorReport
from event_intelligence.multicam import load_camera_topology
from event_intelligence.pipeline import load_pipeline_config
from event_intelligence.retention import load_retention_policy
from event_intelligence.spatial import load_scene_config

CORE_DEPENDENCIES: tuple[tuple[str, str], ...] = (
    ("numpy", "numpy"),
    ("opencv-python", "cv2"),
    ("pyyaml", "yaml"),
    ("shapely", "shapely"),
)

OPTIONAL_DETECTION_EXTRAS: tuple[tuple[str, str], ...] = (
    ("torch", "torch"),
    ("torchvision", "torchvision"),
    ("ultralytics", "ultralytics"),
    ("lap", "lap"),
)


def _installed_version(dist_name: str, module_name: str) -> str | None:
    try:
        return importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        pass
    try:
        mod = importlib.import_module(module_name)
    except ImportError:
        return None
    return str(getattr(mod, "__version__", "unknown"))


def check_python_runtime(min_version: tuple[int, int] = (3, 12)) -> DoctorCheck:
    """Verify the active Python interpreter meets the minimum supported version."""
    current = (sys.version_info.major, sys.version_info.minor, sys.version_info.micro)
    version_str = f"{current[0]}.{current[1]}.{current[2]}"
    ok = (current[0], current[1]) >= min_version
    return DoctorCheck(
        name="python_runtime",
        category="runtime",
        status="ok" if ok else "error",
        summary=(
            f"Python {version_str} meets >= {min_version[0]}.{min_version[1]}"
            if ok
            else f"Python {version_str} is below required >= {min_version[0]}.{min_version[1]}"
        ),
        detail={
            "version": version_str,
            "executable": sys.executable,
            "min_required": f"{min_version[0]}.{min_version[1]}",
        },
    )


def check_core_dependencies() -> list[DoctorCheck]:
    """Check that all locked default runtime dependencies are importable."""
    checks: list[DoctorCheck] = []
    for dist_name, module_name in CORE_DEPENDENCIES:
        ver = _installed_version(dist_name, module_name)
        if ver is not None:
            checks.append(
                DoctorCheck(
                    name=f"dep:{dist_name}",
                    category="dependencies",
                    status="ok",
                    summary=f"{dist_name} {ver} is installed",
                    detail={
                        "distribution": dist_name,
                        "module": module_name,
                        "version": ver,
                    },
                )
            )
        else:
            checks.append(
                DoctorCheck(
                    name=f"dep:{dist_name}",
                    category="dependencies",
                    status="error",
                    summary=f"{dist_name} ({module_name}) is missing",
                    detail={"distribution": dist_name, "module": module_name},
                )
            )
    return checks


def check_optional_detection_extras(*, required: bool = False) -> list[DoctorCheck]:
    """Check optional detection/tracking extras and CUDA availability."""
    checks: list[DoctorCheck] = []
    missing_status = "error" if required else "skip"
    torch_installed = False

    for dist_name, module_name in OPTIONAL_DETECTION_EXTRAS:
        ver = _installed_version(dist_name, module_name)
        if ver is not None:
            if dist_name == "torch":
                torch_installed = True
            checks.append(
                DoctorCheck(
                    name=f"extra:{dist_name}",
                    category="detection",
                    status="ok",
                    summary=f"{dist_name} {ver} is installed",
                    detail={
                        "distribution": dist_name,
                        "module": module_name,
                        "version": ver,
                    },
                )
            )
        else:
            checks.append(
                DoctorCheck(
                    name=f"extra:{dist_name}",
                    category="detection",
                    status=missing_status,
                    summary=f"Optional extra {dist_name} is not installed",
                    detail={"distribution": dist_name, "module": module_name},
                )
            )

    if torch_installed:
        try:
            torch_mod = importlib.import_module("torch")
            cuda_available = bool(torch_mod.cuda.is_available())
            device_name = (
                str(torch_mod.cuda.get_device_name(0)) if cuda_available else None
            )
            checks.append(
                DoctorCheck(
                    name="cuda_runtime",
                    category="detection",
                    status="ok" if cuda_available else "warn",
                    summary=(
                        f"CUDA available ({device_name})"
                        if cuda_available
                        else "CUDA not available; detection will run on CPU"
                    ),
                    detail={
                        "cuda_available": cuda_available,
                        "device_name": device_name,
                    },
                )
            )
        except (
            AttributeError,
            ImportError,
            OSError,
            RuntimeError,
        ) as exc:  # pragma: no cover - defensive runtime probe
            checks.append(
                DoctorCheck(
                    name="cuda_runtime",
                    category="detection",
                    status="warn",
                    summary=f"Failed to query CUDA availability: {exc}",
                    detail={"error": str(exc)},
                )
            )
    else:
        checks.append(
            DoctorCheck(
                name="cuda_runtime",
                category="detection",
                status="skip",
                summary="Skipped CUDA probe because torch is not installed",
                detail={"cuda_available": False},
            )
        )

    return checks


def _select_config_loader(path: Path) -> tuple[str, Callable[[Path], object]]:
    name = path.name.lower()
    if name.startswith("alert_policy"):
        return ("alert_policy", load_alert_policy)
    if name.startswith("retention_policy"):
        return ("retention_policy", load_retention_policy)
    if name.startswith("batch_manifest"):
        return ("batch_manifest", load_batch_manifest)
    if name.startswith("camera_topology"):
        return ("camera_topology", load_camera_topology)
    if name.startswith("regression_policy"):
        return ("regression_policy", load_regression_policy)
    if name.startswith("pipeline"):
        return ("pipeline_config", load_pipeline_config)
    if name.startswith("scene"):
        return ("scene_config", load_scene_config)
    return ("yaml", lambda p: yaml.safe_load(p.read_text(encoding="utf-8")))


def check_configs_directory(configs_dir: str | Path) -> list[DoctorCheck]:
    """Validate every YAML configuration file under ``configs_dir``."""
    root = Path(configs_dir)
    if not root.exists():
        return [
            DoctorCheck(
                name="configs_dir",
                category="configs",
                status="warn",
                summary=f"Configs directory does not exist: {root.as_posix()}",
                detail={"configs_dir": root.as_posix()},
            )
        ]

    yaml_files = sorted(
        p
        for p in root.iterdir()
        if p.is_file() and p.suffix.lower() in {".yaml", ".yml"}
    )
    if not yaml_files:
        return [
            DoctorCheck(
                name="configs_dir",
                category="configs",
                status="warn",
                summary=f"No YAML config files found in {root.as_posix()}",
                detail={"configs_dir": root.as_posix()},
            )
        ]

    checks: list[DoctorCheck] = []
    for path in yaml_files:
        kind, loader = _select_config_loader(path)
        try:
            loader(path)
        except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
            checks.append(
                DoctorCheck(
                    name=f"config:{path.name}",
                    category="configs",
                    status="error",
                    summary=f"Invalid {kind} {path.name}: {exc}",
                    detail={
                        "path": path.as_posix(),
                        "kind": kind,
                        "error": str(exc),
                    },
                )
            )
        else:
            checks.append(
                DoctorCheck(
                    name=f"config:{path.name}",
                    category="configs",
                    status="ok",
                    summary=f"Validated {kind} {path.name}",
                    detail={"path": path.as_posix(), "kind": kind},
                )
            )
    return checks


def check_artifact_roots(roots: Sequence[str | Path]) -> list[DoctorCheck]:
    """Report existence and immediate subdirectory counts for artifact roots."""
    checks: list[DoctorCheck] = []
    for raw_root in roots:
        root = Path(raw_root)
        posix_path = root.as_posix()
        if not root.exists():
            checks.append(
                DoctorCheck(
                    name=f"root:{posix_path}",
                    category="artifacts",
                    status="warn",
                    summary=f"Artifact root not found: {posix_path}",
                    detail={"path": posix_path, "exists": False},
                )
            )
            continue
        if not root.is_dir():
            checks.append(
                DoctorCheck(
                    name=f"root:{posix_path}",
                    category="artifacts",
                    status="error",
                    summary=f"Artifact root is not a directory: {posix_path}",
                    detail={"path": posix_path, "exists": True, "is_dir": False},
                )
            )
            continue
        child_dirs = sum(1 for child in root.iterdir() if child.is_dir())
        checks.append(
            DoctorCheck(
                name=f"root:{posix_path}",
                category="artifacts",
                status="ok",
                summary=f"Artifact root present: {posix_path} ({child_dirs} subdirs)",
                detail={
                    "path": posix_path,
                    "exists": True,
                    "is_dir": True,
                    "subdir_count": child_dirs,
                },
            )
        )
    return checks


def run_doctor_checks(
    *,
    configs_dir: str | Path | None = "configs",
    roots: Sequence[str | Path] = (),
    require_detection: bool = False,
    min_python: tuple[int, int] = (3, 12),
    generated_at: str | None = None,
) -> DoctorReport:
    """Run all configured readiness checks and return a ``DoctorReport``."""
    checks: list[DoctorCheck] = [
        check_python_runtime(min_version=min_python),
        *check_core_dependencies(),
        *check_optional_detection_extras(required=require_detection),
    ]
    if configs_dir is not None:
        checks.extend(check_configs_directory(configs_dir))
    if roots:
        checks.extend(check_artifact_roots(roots))

    timestamp = generated_at or datetime.now(UTC).isoformat(timespec="seconds")
    return DoctorReport(
        generated_at=timestamp,
        python_version=platform.python_version(),
        platform=platform.platform(),
        checks=tuple(checks),
    )
