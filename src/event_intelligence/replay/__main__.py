"""CLI entrypoint for ``event-intelligence replay`` / ``python -m event_intelligence.replay``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from event_intelligence.cases.types import (
    VALID_REDACTION_METHODS,
    VALID_REDACTION_MODES,
    RedactionConfig,
)
from event_intelligence.replay.renderer import render_replay_video
from event_intelligence.replay.types import ReplayConfig


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for offline video replay and redacted review rendering."""
    parser = argparse.ArgumentParser(
        prog="event-intelligence replay",
        description=(
            "Render a selective, annotated, optionally privacy-redacted MP4 review "
            "video from source footage and an existing intelligence.db."
        ),
    )
    parser.add_argument(
        "--video",
        required=True,
        metavar="VIDEO_PATH",
        help="Path to source video file or MOT17 frame-sequence directory.",
    )
    parser.add_argument(
        "--db",
        required=True,
        metavar="INTELLIGENCE_DB",
        help="Path to SQLite intelligence.db produced by the CV pipeline.",
    )
    parser.add_argument(
        "--output",
        required=True,
        metavar="OUTPUT_MP4",
        help="Destination path for the rendered review video.",
    )
    parser.add_argument(
        "--camera",
        default="",
        help="Optional camera_id filter for multi-camera intelligence.db.",
    )
    parser.add_argument(
        "--scene-config",
        help="Optional scene_config.yaml path to draw polygon zones and tripwire lines.",
    )
    parser.add_argument(
        "--track-id",
        dest="track_ids",
        action="append",
        type=int,
        help="Restrict rendered boxes/trails to specific track ID(s) (repeatable).",
    )
    parser.add_argument(
        "--highlight-track",
        type=int,
        help="Highlight one subject track ID (and keep it unredacted under --redact bystanders).",
    )
    parser.add_argument(
        "--start-time",
        type=float,
        help="Optional clip start time in seconds.",
    )
    parser.add_argument(
        "--end-time",
        type=float,
        help="Optional clip end time in seconds.",
    )
    parser.add_argument(
        "--trail-length",
        type=int,
        default=25,
        help="Number of trailing trajectory points to draw per track (default: 25).",
    )
    parser.add_argument(
        "--no-boxes",
        action="store_true",
        help="Hide person bounding boxes and track ID labels.",
    )
    parser.add_argument(
        "--no-trails",
        action="store_true",
        help="Hide trailing trajectory polylines.",
    )
    parser.add_argument(
        "--no-zones",
        action="store_true",
        help="Hide polygon zones and tripwire lines even if --scene-config is set.",
    )
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Hide top telemetry HUD bar and active event banners.",
    )
    parser.add_argument(
        "--redact",
        default="none",
        choices=sorted(VALID_REDACTION_MODES),
        help="Frame-by-frame visual privacy redaction mode (default: none).",
    )
    parser.add_argument(
        "--redact-method",
        default="blur",
        choices=sorted(VALID_REDACTION_METHODS),
        help="Visual redaction method when --redact != none (default: blur).",
    )
    parser.add_argument(
        "--codec",
        default="mp4v",
        help="Preferred 4-char OpenCV FourCC codec (default: mp4v, falls back to MJPG).",
    )
    parser.add_argument(
        "--manifest",
        help="Optional explicit path for replay_manifest.json (default: next to --output).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable ReplayManifest JSON to stdout.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the offline video replay CLI."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        redaction = RedactionConfig(
            mode=args.redact,
            method=args.redact_method,
        )
        config = ReplayConfig(
            camera_id=args.camera,
            track_ids=tuple(args.track_ids or ()),
            highlight_track_id=args.highlight_track,
            start_time=args.start_time,
            end_time=args.end_time,
            trail_length=args.trail_length,
            show_boxes=not args.no_boxes,
            show_trails=not args.no_trails,
            show_zones=not args.no_zones,
            show_hud=not args.no_hud,
            redaction=redaction,
            codec=args.codec,
        )
    except ValueError as exc:
        print(f"Invalid replay configuration: {exc}", file=sys.stderr)
        return 2

    try:
        manifest = render_replay_video(
            args.video,
            args.db,
            args.output,
            config=config,
            scene_config_path=args.scene_config,
            manifest_path=args.manifest,
        )
    except (OSError, ValueError) as exc:
        print(f"Replay rendering failed: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(manifest.to_dict(), indent=2))
    else:
        print(
            f"Rendered replay -> {manifest.output_video_path} "
            f"(frames={manifest.rendered_frames}, redacted_frames={manifest.redacted_frames}, "
            f"tracks={len(manifest.unique_tracks)}, codec={manifest.codec_used}, "
            f"sha256={manifest.output_sha256[:16]}...)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
