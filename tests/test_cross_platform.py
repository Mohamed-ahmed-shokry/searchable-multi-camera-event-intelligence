"""Cross-platform portability regression tests (Windows + Linux/POSIX invariants)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from helpers import make_sequence, make_video

from event_intelligence.multicam import analyze_multi_camera_correlation
from event_intelligence.storage import (
    SCHEMA_DDL,
    export_journey_bundle,
    insert_cross_camera_correlation,
    query_cross_camera_journeys,
)
from event_intelligence.video import VideoSource


class TestCrossPlatformPortability(unittest.TestCase):
    """Verify video I/O, POSIX relative links, and CLI invocation across OSes."""

    def test_video_writer_and_sequence_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clip_path = make_video(root, name="portable.avi", count=6)
            seq_path = make_sequence(root, name="portable_seq", count=6)

            with VideoSource(clip_path) as src:
                self.assertEqual(len(src), 6)
                self.assertEqual((src.metadata.width, src.metadata.height), (64, 48))
                frames = [src.read_frame(i) for i in range(len(src))]
                self.assertEqual(len(frames), 6)

            with VideoSource(seq_path) as src:
                self.assertEqual(len(src), 6)
                self.assertEqual((src.metadata.width, src.metadata.height), (64, 48))
                frames = [src.read_frame(i) for i in range(len(src))]
                self.assertEqual(len(frames), 6)

    def test_journey_bundle_uses_posix_forward_slash_media_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "intelligence.db"
            snap_file = root / "cameras" / "cam_a" / "snapshots" / "ev1.jpg"
            snap_file.parent.mkdir(parents=True, exist_ok=True)
            snap_file.write_bytes(b"fake-jpg")

            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.executescript(SCHEMA_DDL)
                conn.executemany(
                    "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [
                        ("cam_a", "a.mp4", 10.0, 640, 480, 100, ""),
                        ("cam_b", "b.mp4", 10.0, 640, 480, 100, ""),
                    ],
                )
                conn.executemany(
                    "INSERT INTO tracks VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        (1, "cam_a", 0, 20, 21, 2.0, 2, 50.0),
                        (2, "cam_b", 40, 60, 21, 2.0, 2, 50.0),
                    ],
                )
                conn.executemany(
                    "INSERT INTO trajectories VALUES (?, ?, ?, ?, ?, ?)",
                    [
                        (1, "cam_a", 0, 0.0, 10.0, 10.0),
                        (1, "cam_a", 20, 2.0, 30.0, 10.0),
                        (2, "cam_b", 40, 4.0, 10.0, 10.0),
                        (2, "cam_b", 60, 6.0, 30.0, 10.0),
                    ],
                )
                conn.execute(
                    "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        "ev_1",
                        "cam_a",
                        "dwell_time_event",
                        1,
                        "zone_a",
                        0.0,
                        2.0,
                        2.0,
                        "snapshots/ev1.jpg",
                        "",
                        "",
                        "",
                    ),
                )
                conn.commit()

            report = analyze_multi_camera_correlation(db_path)
            insert_cross_camera_correlation(db_path, report)
            jid = query_cross_camera_journeys(db_path)[0].journey_id

            manifest = export_journey_bundle(db_path, jid, root / "bundle")
            self.assertEqual(len(manifest.copied_media), 1)
            for rel_path in manifest.copied_media.values():
                self.assertNotIn("\\", rel_path)
                self.assertTrue(rel_path.startswith("media/"))

            manifest_data = json.loads(
                Path(manifest.manifest_path).read_text(encoding="utf-8")
            )
            for rel_path in manifest_data["copied_media"].values():
                self.assertNotIn("\\", rel_path)

            md_text = Path(manifest.report_path).read_text(encoding="utf-8")
            self.assertIn("(media/cam_a_ev_1_snapshot.jpg)", md_text)

    def test_subprocess_module_cli_smoke(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "event_intelligence", "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("event-intelligence ", proc.stdout)


if __name__ == "__main__":
    unittest.main()
