"""Unit and CLI integration tests for Phase 11t forensic cases and visual redaction."""

from __future__ import annotations

import unittest

import numpy as np

from event_intelligence.cases import (
    BoundingBox,
    RedactionConfig,
    clamp_box,
    redact_image_regions,
)


def _make_textured_frame(width: int = 200, height: int = 120) -> np.ndarray:
    """Create a deterministic high-contrast BGR checkerboard frame for redaction tests."""
    y_idx, x_idx = np.indices((height, width))
    checker = ((x_idx // 4 + y_idx // 4) % 2).astype(np.uint8)
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:, :, 0] = checker * 240
    frame[:, :, 1] = (1 - checker) * 200
    frame[:, :, 2] = ((x_idx * 3 + y_idx * 5) % 256).astype(np.uint8)
    return frame


class TestRedactionConfigAndOpenCV(unittest.TestCase):
    """Tests for RedactionConfig validation, box clamping, and OpenCV redaction."""

    def test_redaction_config_validation(self) -> None:
        cfg = RedactionConfig(mode="bystanders", method="pixelate", pixel_block_size=8)
        self.assertEqual(cfg.mode, "bystanders")
        self.assertEqual(cfg.method, "pixelate")

        with self.assertRaises(ValueError):
            RedactionConfig(mode="unknown")
        with self.assertRaises(ValueError):
            RedactionConfig(method="mosaic")
        with self.assertRaises(ValueError):
            RedactionConfig(kernel_size=4)
        with self.assertRaises(ValueError):
            RedactionConfig(pixel_block_size=1)
        with self.assertRaises(ValueError):
            RedactionConfig(padding_px=-1)

    def test_clamp_box_bounds_and_invalid(self) -> None:
        box = BoundingBox(track_id=1, x1=-10.2, y1=5.4, x2=250.8, y2=130.1)
        self.assertEqual(
            clamp_box(box, width=200, height=120, padding_px=2), (0, 3, 200, 120)
        )
        empty = BoundingBox(track_id=2, x1=300.0, y1=10.0, x2=350.0, y2=50.0)
        self.assertIsNone(clamp_box(empty, width=200, height=120))

    def test_redact_bystanders_preserves_subject_blur_and_pixelate(self) -> None:
        frame = _make_textured_frame()
        boxes = (
            BoundingBox(track_id=1, x1=10, y1=10, x2=70, y2=90),
            BoundingBox(track_id=2, x1=110, y1=15, x2=180, y2=100),
        )
        for method in ("blur", "pixelate"):
            with self.subTest(method=method):
                cfg = RedactionConfig(
                    mode="bystanders", method=method, kernel_size=15, padding_px=0
                )
                out, redacted_ids = redact_image_regions(
                    frame, boxes, cfg, subject_track_id=1
                )
                self.assertEqual(redacted_ids, (2,))
                # Subject box (track 1) must be pixel-identical to original
                self.assertTrue(np.array_equal(out[10:90, 10:70], frame[10:90, 10:70]))
                # Bystander box (track 2) must be visually altered
                self.assertFalse(
                    np.array_equal(out[15:100, 110:180], frame[15:100, 110:180])
                )

    def test_redact_all_and_none_modes(self) -> None:
        frame = _make_textured_frame()
        boxes = (
            BoundingBox(track_id=1, x1=10, y1=10, x2=70, y2=90),
            BoundingBox(track_id=2, x1=110, y1=15, x2=180, y2=100),
        )
        out_none, ids_none = redact_image_regions(
            frame, boxes, RedactionConfig(mode="none"), subject_track_id=1
        )
        self.assertEqual(ids_none, ())
        self.assertTrue(np.array_equal(out_none, frame))

        out_all, ids_all = redact_image_regions(
            frame,
            boxes,
            RedactionConfig(mode="all", method="blur", kernel_size=15, padding_px=0),
            subject_track_id=1,
        )
        self.assertEqual(ids_all, (1, 2))
        self.assertFalse(np.array_equal(out_all[10:90, 10:70], frame[10:90, 10:70]))
        self.assertFalse(
            np.array_equal(out_all[15:100, 110:180], frame[15:100, 110:180])
        )
