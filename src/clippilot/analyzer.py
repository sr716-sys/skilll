"""FFmpeg-powered edit-prep reports."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .media import (
    ClipPilotError,
    detect_scenes,
    detect_silence,
    discover_media,
    probe_media,
    require_tool,
)


def analyze(source: Path, output: Path, *, scene_threshold: float,
            silence_noise: str, silence_duration: float) -> dict[str, Any]:
    source = source.expanduser().resolve()
    output = output.expanduser().resolve()
    if not source.is_dir():
        raise ClipPilotError(f"Input folder does not exist or is not a directory: {source}")
    if not 0 < scene_threshold <= 1:
        raise ClipPilotError("Scene threshold must be greater than 0 and at most 1.")
    if silence_duration <= 0:
        raise ClipPilotError("Silence duration must be greater than 0.")

    videos = discover_media(source, kinds={"video"})
    ffprobe = require_tool("ffprobe")
    ffmpeg = require_tool("ffmpeg")
    clips: list[dict[str, Any]] = []
    for path in videos:
        metadata = probe_media(path, ffprobe)
        video_streams = metadata["video_streams"]
        audio_streams = metadata["audio_streams"]
        scenes = detect_scenes(path, ffmpeg, scene_threshold) if video_streams else []
        silences = (detect_silence(path, ffmpeg, silence_noise, silence_duration)
                    if audio_streams else [])
        clips.append({
            "file": path.relative_to(source).as_posix(),
            "duration_seconds": metadata["duration_seconds"],
            "video_streams": video_streams,
            "audio_streams": audio_streams,
            "scene_changes_seconds": scenes,
            "silence_ranges": silences,
        })

    report = {
        "source": str(source),
        "clip_count": len(clips),
        "scene_threshold": scene_threshold,
        "silence_noise": silence_noise,
        "silence_minimum_duration_seconds": silence_duration,
        "clips": clips,
    }
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / "clip-pilot-report.json"
    csv_path = output / "clip-pilot-report.csv"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "file", "duration_seconds", "video_streams", "audio_streams",
            "scene_changes_seconds", "silence_ranges",
        ])
        writer.writeheader()
        for clip in clips:
            writer.writerow({key: json.dumps(value) if isinstance(value, (list, dict)) else value
                             for key, value in clip.items()})
    return {"clip_count": len(clips), "json_report": str(json_path), "csv_report": str(csv_path)}
