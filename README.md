# ClipPilot — Video Editing Workflow Automation

**A Python toolkit for speeding up real-world video editing prep.** Organize raw footage without overwriting files, then create a report with clip metadata, scene-change timestamps, and detected silence—ready to guide your edit in Premiere Pro, DaVinci Resolve, or another NLE.

> ClipPilot prepares footage and edit notes; it does not modify or render your original media.

## About the creator

Hey! I'm **Shantanu Raj**, a passionate Video Editor, Python Developer, and Digital Creator. I love combining creativity, technology, and visual storytelling to create unique digital experiences. My journey is about learning, experimenting, and turning ideas into reality.

ClipPilot brings those interests together in a practical project: using Python automation to make the video-editing workflow faster and more organized.

### Skills behind this project

- **Video editing** — creative editing and visual storytelling
- **Python development** — automation and practical tools
- **Digital creation** — combining technology and creativity to build engaging experiences

## What it does

- **Organize** video, audio, and image assets into a clean project folder. Existing files are never overwritten, and a CSV manifest records each copy.
- **Analyze** video clips with `ffprobe` and `ffmpeg`: duration, codecs, resolution, frame rate, scene changes, and silence ranges.
- **Export** readable JSON and CSV reports for handoff, review, or your next automation step.
- **Run safely**: standard-library Python only, explicit input/output paths, and no shell commands constructed from user input.

## Requirements

- Python 3.10+
- FFmpeg and FFprobe on your `PATH` for analysis (organization works without them)

Check FFmpeg is installed with `ffmpeg -version` and `ffprobe -version`.

## Install

```bash
git clone https://github.com/sr716-sys/skilll.git
cd skilll
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -e .
```

## Quick start

```bash
# Copy footage into organized folders and write a manifest
clippilot organize /path/to/footage --output /path/to/MyFilm

# Preview the planned copy operations without changing files
clippilot organize /path/to/footage --output /path/to/MyFilm --dry-run

# Analyze video clips and write JSON + CSV edit-prep reports
clippilot analyze /path/to/footage --output /path/to/MyFilm/reports

# Tune scene sensitivity and silence detection
clippilot analyze /path/to/footage --output ./reports \\
  --scene-threshold 0.35 --silence-noise -35dB --silence-duration 0.5
```

The organizer copies into `MyFilm/media/video`, `MyFilm/media/audio`, and `MyFilm/media/images`, preserving subfolders. It skips files that already exist at their destination and records them as `skipped_existing` in `manifest.csv`. A dry run prints the plan and does not create output files.

Analysis creates `clip-pilot-report.json` and `clip-pilot-report.csv` in the output directory. Scene timestamps and silence ranges are in seconds. Scene detection can take time because FFmpeg decodes the clips; the first run on large footage may take a while.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Project layout

```text
src/clippilot/   CLI, safe organizer, and media analysis
tests/           Focused standard-library tests
```

## Roadmap

- Optional subtitle/caption export and proxy-generation presets
- NLE-friendly marker files (such as DaVinci Resolve / Premiere formats)
- Configurable project templates and batch workflows

## License

MIT (see `LICENSE`).
