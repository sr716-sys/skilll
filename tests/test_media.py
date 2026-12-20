import unittest
from pathlib import Path

from clippilot.media import media_kind


class MediaKindTests(unittest.TestCase):
    def test_classifies_common_editing_formats_case_insensitively(self):
        self.assertEqual(media_kind(Path("CAMERA.MOV")), "video")
        self.assertEqual(media_kind(Path("music.FLAC")), "audio")
        self.assertEqual(media_kind(Path("logo.PNG")), "images")
        self.assertIsNone(media_kind(Path("notes.txt")))


if __name__ == "__main__":
    unittest.main()
