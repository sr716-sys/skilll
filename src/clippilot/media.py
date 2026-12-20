"""Media discovery and external-tool helpers."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

VIDEO_EXTENSIONS = {
    ".3gp", ".avi", ".flv", ".m2ts", ".m4v", ".mkv", ".mov", ".mp4",
    ".mpeg", ".mpg", ".mts", ".mxf", ".ogv", ".ts", ".webm", ".wmv",
}
AUDIO_EXTENSIONS = {
    ".aac", ".aif", ".aiff", ".alac", ".flac", ".m4a", ".mp3", ".ogg",
    ".opus", ".wav", ".wma",
}
IMAGE_EXTENSIONS = {
    ".bmp", ".gif", ".heic", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp",
}


class ClipPilotError(Exception):
    """An expected, user-actionable ClipPilot error."""


def media_kind(path: Path) -> str | None:
    suffix = path.suffix.lower()
    if suffix in VIDEO_EXTENSIONS:
        return "video"
    if suffix in AUDIO_EXTENSIONS:
        return "audio"
    if suffix in IMAGE_EXTENSIONS:
        return "images"
    return None


def discover_media(root: Path, *, kinds: set[str] | None = None,
                   excluded_root: Path | None = None) -> list[Path]:
    root = root.resolve()
    excluded = excluded_root.resolve() if excluded_root else None
    found: list[Path] = []
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        resolved = path.resolve()
        if excluded and resolved.is_relative_to(excluded):
            continue
        kind = media_kind(path)
        if kind and (kinds is None or kind in kinds):
            found.append(path)
    return sorted(found, key=lambda item: item.as_posix().casefold())


def require_tool(name: str) -> str:
    executable = shutil.which(name)
    if not executable:
        raise ClipPilotError(
            f"Required program '{name}' was not found on PATH. Install FFmpeg and try again."
        )
    return executable


def run_media_command(command: list[str], *, timeout: int = 3600) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, check=False, timeout=timeout
        )
    except subprocess.TimeoutExpired as exc:
        raise ClipPilotError(f"Media command timed out after {timeout} seconds.") from exc
    if result.returncode:
        details = (result.stderr or result.stdout).strip()[-1200:]
        raise ClipPilotError(f"Media command failed ({result.returncode}): {details}")
    return result


def probe_media(path: Path, ffprobe: str) -> dict[str, Any]:
    command = [
        ffprobe, "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels",
        "-of", "json", str(path),
    ]
    try:
        result = run_media_command(command, timeout=120)
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ClipPilotError(f"FFprobe returned invalid metadata for '{path}'.") from exc

    try:
        duration = float(data.get("format", {}).get("duration", 0))
    except (TypeError, ValueError):
        duration = 0.0
    streams = data.get("streams", [])
    return {
        "duration_seconds": duration,
        "video_streams": [stream for stream in streams if stream.get("codec_type") == "video"],
        "audio_streams": [stream for stream in streams if stream.get("codec_type") == "audio"],
    }


def detect_scenes(path: Path, ffmpeg: str, threshold: float) -> list[float]:
    result = run_media_command([
        ffmpeg, "-hide_banner", "-loglevel", "info", "-i", str(path),
        "-vf", f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-",
    ])
    import re

    return [float(match) for match in re.findall(r"pts_time:([0-9]+(?:\.[0-9]+)?)", result.stderr)]


def detect_silence(path: Path, ffmpeg: str, noise: str, duration: float) -> list[dict[str, float | None]]:
    result = run_media_command([
        ffmpeg, "-hide_banner", "-loglevel", "info", "-i", str(path), "-vn",
        "-af", f"silencedetect=noise={noise}:d={duration}", "-f", "null", "-",
    ])
    import re

    ranges: list[dict[str, float | None]] = []
    silence_start: float | None = None
    for line in result.stderr.splitlines():
        start = re.search(r"silence_start:\s*(-?[0-9]+(?:\.[0-9]+)?)", line)
        if start:
            silence_start = float(start.group(1))
        end = re.search(
            r"silence_end:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*\|\s*silence_duration:\s*([0-9]+(?:\.[0-9]+)?)",
            line,
        )
        if end and silence_start is not None:
            ranges.append({"start_seconds": silence_start,
                           "end_seconds": float(end.group(1)),
                           "duration_seconds": float(end.group(2))})
            silence_start = None
    if silence_start is not None:
        ranges.append({"start_seconds": silence_start, "end_seconds": None,
                       "duration_seconds": None})
    return ranges
