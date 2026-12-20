"""Command-line interface for ClipPilot."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyzer import analyze
from .media import ClipPilotError
from .organizer import organize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clippilot", description="Organize footage and prepare video edit reports."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    organize_parser = commands.add_parser("organize", help="Copy footage into project folders safely.")
    organize_parser.add_argument("source", type=Path, help="Folder containing raw media")
    organize_parser.add_argument("--output", required=True, type=Path, help="Destination project folder")
    organize_parser.add_argument("--dry-run", action="store_true", help="Show the plan without copying files")

    analyze_parser = commands.add_parser("analyze", help="Detect clip metadata, scene changes, and silence.")
    analyze_parser.add_argument("source", type=Path, help="Folder containing video clips")
    analyze_parser.add_argument("--output", required=True, type=Path, help="Folder for JSON and CSV reports")
    analyze_parser.add_argument("--scene-threshold", type=float, default=0.35,
                                help="Scene-change sensitivity from >0 to 1 (default: 0.35)")
    analyze_parser.add_argument("--silence-noise", default="-35dB",
                                help="Silence threshold accepted by FFmpeg (default: -35dB)")
    analyze_parser.add_argument("--silence-duration", type=float, default=0.5,
                                help="Minimum silence duration in seconds (default: 0.5)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "organize":
            result = organize(args.source, args.output, dry_run=args.dry_run)
        else:
            result = analyze(
                args.source, args.output,
                scene_threshold=args.scene_threshold,
                silence_noise=args.silence_noise,
                silence_duration=args.silence_duration,
            )
    except (ClipPilotError, OSError) as exc:
        print(f"clippilot: error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0
