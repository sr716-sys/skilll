"""Non-destructive footage organization."""

from __future__ import annotations

import csv
import shutil
from pathlib import Path
from typing import Any

from .media import ClipPilotError, discover_media, media_kind


def organize(source: Path, output: Path, *, dry_run: bool = False) -> dict[str, Any]:
    source = source.expanduser().resolve()
    output = output.expanduser().resolve()
    if not source.is_dir():
        raise ClipPilotError(f"Input folder does not exist or is not a directory: {source}")
    if source == output:
        raise ClipPilotError("Output folder must be different from the input folder.")

    files = discover_media(source, excluded_root=output)
    records: list[dict[str, str]] = []
    counts = {"video": 0, "audio": 0, "images": 0, "skipped_existing": 0}

    for item in files:
        kind = media_kind(item)
        if kind is None:
            continue
        destination = output / "media" / kind / item.relative_to(source)
        status = "planned" if dry_run else "copied"
        if not dry_run:
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                with item.open("rb") as source_file, destination.open("xb") as destination_file:
                    shutil.copyfileobj(source_file, destination_file)
                shutil.copystat(item, destination)
            except FileExistsError:
                status = "skipped_existing"
                counts["skipped_existing"] += 1
            except OSError:
                if destination.exists():
                    destination.unlink()
                raise
        if status != "skipped_existing":
            counts[kind] += 1
        records.append({
            "source": item.relative_to(source).as_posix(),
            "destination": destination.relative_to(output).as_posix(),
            "kind": kind,
            "status": status,
        })

    if not dry_run:
        output.mkdir(parents=True, exist_ok=True)
        manifest = output / "manifest.csv"
        with manifest.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["source", "destination", "kind", "status"])
            writer.writeheader()
            writer.writerows(records)
    return {"files_found": len(files), **counts, "dry_run": dry_run}
