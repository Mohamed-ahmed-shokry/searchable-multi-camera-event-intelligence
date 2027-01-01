"""Unit and CLI integration tests for Phase 11y offline video replay."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from event_intelligence.replay import ReplayConfig, load_replay_data
from event_intelligence.storage.search_events import SCHEMA_DDL


def _create_replay_db(db_path: Path) -> Path:
    """Create a synthetic multi-camera intelligence.db with tracks, trajectories, and events."""
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.executescript(SCHEMA_DDL)
        conn.execute(
            "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("cam_a", "cam_a.mp4", 10.0, 200, 120, 20, "2027-01-01T00:00:00Z"),
        )
        for fid in range(10):
            ts = fid / 10.0
            # Track 1 (subject) moves right on cam_a
            x1 = 10.0 + fid * 4.0
            conn.execute(
                "INSERT INTO track_observations (camera_id, frame_id, track_id, x1, y1, x2, y2, confidence) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("cam_a", fid, 1, x1, 20.0, x1 + 40.0, 90.0, 0.92),
            )
            conn.execute(
                "INSERT INTO trajectories VALUES (?, ?, ?, ?, ?, ?)",
                (1, "cam_a", fid, ts, x1 + 20.0, 90.0),
            )
            # Track 2 (bystander) stationary on right side of cam_a
            conn.execute(
                "INSERT INTO track_observations (camera_id, frame_id, track_id, x1, y1, x2, y2, confidence) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("cam_a", fid, 2, 120.0, 25.0, 180.0, 100.0, 0.86),
            )
            conn.execute(
                "INSERT INTO trajectories VALUES (?, ?, ?, ?, ?, ?)",
                (2, "cam_a", fid, ts, 150.0, 100.0),
            )
            # Different camera track should be filtered out when camera_id="cam_a"
            conn.execute(
                "INSERT INTO track_observations (camera_id, frame_id, track_id, x1, y1, x2, y2, confidence) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("cam_b", fid, 99, 5.0, 5.0, 35.0, 50.0, 0.95),
            )
        conn.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "evt_0001",
                "cam_a",
                "dwell_time_event",
                1,
                "entrance",
                0.2,
                0.8,
                0.6,
                "",
                "",
                "",
                "",
            ),
        )
        conn.commit()
    return db_path


class TestReplayConfigAndLoader(unittest.TestCase):
    """Tests for ReplayConfig validation and SQLite load_replay_data."""

    def test_replay_config_validation(self) -> None:
        cfg = ReplayConfig(start_time=0.0, end_time=2.5, trail_length=15)
        self.assertEqual(cfg.trail_length, 15)
        with self.assertRaises(ValueError):
            ReplayConfig(trail_length=-1)
        with self.assertRaises(ValueError):
            ReplayConfig(start_time=-0.5)
        with self.assertRaises(ValueError):
            ReplayConfig(start_time=3.0, end_time=2.0)
        with self.assertRaises(ValueError):
            ReplayConfig(codec="bad")

    def test_load_replay_data_filters_camera_and_frame_range(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = _create_replay_db(Path(tmp) / "intelligence.db")
            data = load_replay_data(
                db_path, camera_id="cam_a", start_frame=2, end_frame=6
            )
            self.assertEqual(sorted(data.observations_by_frame.keys()), [2, 3, 4, 5])
            tids = {obs.track_id for obs in data.observations_by_frame[2]}
            self.assertEqual(tids, {1, 2})
            self.assertEqual(len(data.events), 1)
            self.assertTrue(data.events[0].is_active_at(0.5))
            self.assertFalse(data.events[0].is_active_at(0.9))

            with self.assertRaises(FileNotFoundError):
                load_replay_data(Path(tmp) / "missing.db")

    def test_load_replay_data_legacy_schema_without_camera_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "legacy.db"
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.executescript(
                    """
                    CREATE TABLE track_observations (
                        frame_id INTEGER, track_id INTEGER,
                        x1 REAL, y1 REAL, x2 REAL, y2 REAL, confidence REAL
                    );
                    CREATE TABLE trajectories (
                        track_id INTEGER, frame_id INTEGER, timestamp REAL, x REAL, y REAL
                    );
                    CREATE TABLE events (
                        event_id TEXT, event_type TEXT, track_id INTEGER,
                        zone_id TEXT, start_time REAL, end_time REAL
                    );
                    """
                )
                conn.execute(
                    "INSERT INTO track_observations VALUES (0, 7, 10, 10, 50, 80, 0.9)"
                )
                conn.execute("INSERT INTO trajectories VALUES (7, 0, 0.0, 30.0, 80.0)")
                conn.execute(
                    "INSERT INTO events VALUES ('e1', 'dwell_time_event', 7, 'z1', 0.0, 1.0)"
                )
                conn.commit()
            data = load_replay_data(db_path)
            self.assertEqual(len(data.observations_by_frame[0]), 1)
            self.assertEqual(data.observations_by_frame[0][0].track_id, 7)
            self.assertEqual(len(data.events), 1)
