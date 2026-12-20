import csv
import tempfile
import unittest
from pathlib import Path

from clippilot.media import ClipPilotError
from clippilot.organizer import organize


class OrganizerTests(unittest.TestCase):
    def test_copies_into_media_type_folders_and_writes_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "raw"
            source.mkdir()
            nested = source / "day-1"
            nested.mkdir()
            (nested / "take.MP4").write_bytes(b"video")
            (source / "voice.wav").write_bytes(b"audio")
            output = root / "project"

            result = organize(source, output)

            self.assertEqual(result["files_found"], 2)
            self.assertEqual((output / "media/video/day-1/take.MP4").read_bytes(), b"video")
            self.assertEqual((output / "media/audio/voice.wav").read_bytes(), b"audio")
            with (output / "manifest.csv").open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(row["status"] == "copied" for row in rows))

    def test_existing_destination_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "raw"
            source.mkdir()
            (source / "clip.mp4").write_bytes(b"new")
            output = root / "project"
            destination = output / "media/video/clip.mp4"
            destination.parent.mkdir(parents=True)
            destination.write_bytes(b"keep")

            result = organize(source, output)

            self.assertEqual(result["skipped_existing"], 1)
            self.assertEqual(destination.read_bytes(), b"keep")

    def test_dry_run_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "raw"
            source.mkdir()
            (source / "clip.mp4").write_bytes(b"video")
            output = root / "project"

            result = organize(source, output, dry_run=True)

            self.assertEqual(result["video"], 1)
            self.assertFalse(output.exists())

    def test_rejects_same_input_and_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaises(ClipPilotError):
                organize(root, root)


if __name__ == "__main__":
    unittest.main()
