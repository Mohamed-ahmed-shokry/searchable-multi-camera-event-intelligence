"""Unit and integration tests for Phase 11o unified CLI and pipeline preflight calibration."""

from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path

from event_intelligence.__main__ import main as cli_main
from event_intelligence.multicam import (
    CameraTopology,
    CameraTransitionRule,
    save_camera_topology,
)
from event_intelligence.storage.search_events import SCHEMA_DDL


class TestUnifiedCliDispatcher(unittest.TestCase):
    """Tests for top-level ``python -m event_intelligence`` subcommand dispatch."""

    def test_help_and_version(self) -> None:
        buf_help = io.StringIO()
        with redirect_stdout(buf_help):
            rc = cli_main(["--help"])
        self.assertEqual(rc, 0)
        out = buf_help.getvalue()
        for sub in ("pipeline", "search", "multicam", "compare", "evaluate"):
            self.assertIn(sub, out)

        buf_empty = io.StringIO()
        with redirect_stdout(buf_empty):
            rc_empty = cli_main([])
        self.assertEqual(rc_empty, 0)
        self.assertIn("subcommands:", buf_empty.getvalue())

        buf_ver = io.StringIO()
        with redirect_stdout(buf_ver):
            rc_ver = cli_main(["--version"])
        self.assertEqual(rc_ver, 0)
        self.assertIn("event-intelligence ", buf_ver.getvalue())

    def test_unknown_subcommand_returns_exit_2(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli_main(["does-not-exist"])
        self.assertEqual(rc, 2)
        self.assertIn("unknown subcommand", err.getvalue())

    def test_all_subcommands_accept_help(self) -> None:
        for sub in (
            "pipeline",
            "search",
            "multicam",
            "compare",
            "evaluate",
            "evaluation",
        ):
            with self.subTest(subcommand=sub):
                buf = io.StringIO()
                with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                    cli_main([sub, "--help"])
                self.assertEqual(ctx.exception.code, 0)
                self.assertIn("usage:", buf.getvalue())

    def test_live_dispatch_search_and_multicam(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "intelligence.db"
            with closing(sqlite3.connect(str(db_path))) as conn:
                conn.executescript(SCHEMA_DDL)
                conn.executemany(
                    "INSERT INTO cameras VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [
                        ("cam_a", "a.mp4", 10.0, 640, 480, 100, ""),
                        ("cam_b", "b.mp4", 10.0, 640, 480, 100, ""),
                    ],
                )
                conn.commit()

            buf_search = io.StringIO()
            with redirect_stdout(buf_search):
                rc_search = cli_main(
                    ["search", "--db", str(db_path), "--cameras", "--json"]
                )
            self.assertEqual(rc_search, 0)
            cams = json.loads(buf_search.getvalue())
            self.assertEqual([c["camera_id"] for c in cams], ["cam_a", "cam_b"])

            topo_path = save_camera_topology(
                CameraTopology(
                    name="cli_test_topo",
                    transitions=(
                        CameraTransitionRule(
                            from_camera="cam_a",
                            to_camera="cam_b",
                            min_transit_seconds=0.0,
                            max_transit_seconds=10.0,
                        ),
                    ),
                ),
                root / "topo.yaml",
            )
            buf_mc = io.StringIO()
            with redirect_stdout(buf_mc):
                rc_mc = cli_main(
                    [
                        "multicam",
                        "--db",
                        str(db_path),
                        "--topology",
                        str(topo_path),
                        "--validate-topology",
                        "--json",
                    ]
                )
            self.assertEqual(rc_mc, 0)
            val_data = json.loads(buf_mc.getvalue())
            self.assertTrue(val_data["valid"])


if __name__ == "__main__":
    unittest.main()
