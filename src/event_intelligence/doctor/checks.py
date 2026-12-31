"""Readiness diagnostic checks for runtime, dependencies, configs, and artifacts."""

from __future__ import annotations

import importlib
import importlib.metadata
import sys

from event_intelligence.doctor.types import DoctorCheck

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
