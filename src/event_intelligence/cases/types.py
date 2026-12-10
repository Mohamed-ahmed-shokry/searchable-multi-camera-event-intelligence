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
