"""OpenCV visual privacy redaction for packaged evidence snapshots."""

from __future__ import annotations

from collections.abc import Sequence

import cv2
import numpy as np

from event_intelligence.cases.types import BoundingBox, RedactionConfig


def clamp_box(
    box: BoundingBox,
    width: int,
    height: int,
    padding_px: int = 0,
) -> tuple[int, int, int, int] | None:
    """Clamp a bounding box with optional padding to valid integer image bounds."""
    if width <= 0 or height <= 0:
        return None
    x1 = max(0, int(np.floor(box.x1)) - padding_px)
    y1 = max(0, int(np.floor(box.y1)) - padding_px)
    x2 = min(width, int(np.ceil(box.x2)) + padding_px)
    y2 = min(height, int(np.ceil(box.y2)) + padding_px)
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1, y1, x2, y2)


def _apply_region_redaction(
    roi: np.ndarray,
    config: RedactionConfig,
) -> np.ndarray:
    """Apply Gaussian blur or block pixelation to a single image ROI."""
    roi_h, roi_w = roi.shape[:2]
    if roi_h < 2 or roi_w < 2:
        return roi.copy()

    if config.method == "pixelate":
        block = max(2, config.pixel_block_size)
        small_w = max(1, roi_w // block)
        small_h = max(1, roi_h // block)
        down = cv2.resize(roi, (small_w, small_h), interpolation=cv2.INTER_AREA)
        return cv2.resize(down, (roi_w, roi_h), interpolation=cv2.INTER_NEAREST)

    k = config.kernel_size
    return cv2.GaussianBlur(roi, (k, k), 0)


def redact_image_regions(
    image: np.ndarray,
    boxes: Sequence[BoundingBox],
    config: RedactionConfig,
    *,
    subject_track_id: int | None = None,
) -> tuple[np.ndarray, tuple[int, ...]]:
    """Redact person bounding boxes in ``image`` according to ``config``.

    Returns ``(redacted_image, redacted_track_ids)``. The input array is never
    mutated in place.
    """
    output = image.copy()
    if config.mode == "none" or not boxes:
        return output, ()

    height, width = output.shape[:2]
    redacted_ids: list[int] = []

    for box in boxes:
        if (
            config.mode == "bystanders"
            and subject_track_id is not None
            and box.track_id == subject_track_id
        ):
            continue
        clamped = clamp_box(
            box, width=width, height=height, padding_px=config.padding_px
        )
        if clamped is None:
            continue
        x1, y1, x2, y2 = clamped
        output[y1:y2, x1:x2] = _apply_region_redaction(output[y1:y2, x1:x2], config)
        redacted_ids.append(box.track_id)

    return output, tuple(sorted(set(redacted_ids)))
