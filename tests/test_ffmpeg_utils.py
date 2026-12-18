import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from ytd import ffmpeg_utils as ff


class FFmpegTests(unittest.TestCase):
    @patch.object(ff.os.path, "isfile", return_value=True)
    @patch.object(ff.subprocess, "run")
    def test_reject_broken_executable(self, run, isfile):
        for failure in (OSError(), subprocess.TimeoutExpired("ffmpeg", 8)):
            run.side_effect = failure
            self.assertFalse(ff.usable_ffmpeg("ffmpeg.exe"))
        run.side_effect = None
        run.return_value = subprocess.CompletedProcess([], 0, b"launcher help")
        self.assertFalse(ff.usable_ffmpeg("ffmpeg.exe"))

    @patch.object(sys, "frozen", True, create=True)
    @patch.object(sys, "_MEIPASS", "bundle", create=True)
    @patch.object(ff, "get_appdata_ffmpeg_dir", return_value="cache")
    @patch.object(ff.shutil, "which", return_value="system-ffmpeg")
    @patch.object(ff, "usable_ffmpeg")
    def test_skip_broken_bundle_and_cache(self, usable, which, cache):
        usable.side_effect = lambda path: path == "system-ffmpeg"
        self.assertEqual(ff.find_ffmpeg(), os.path.abspath("system-ffmpeg"))
        which.return_value = None
        self.assertIsNone(ff.find_ffmpeg())

    @patch.object(ff, "find_ffmpeg", return_value=None)
    @patch.object(ff, "get_appdata_ffmpeg_dir", side_effect=PermissionError)
    def test_unwritable_cache_allows_fallback(self, cache, find):
        self.assertIsNone(ff.download_ffmpeg_if_missing())
