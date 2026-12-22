import io
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from ytd import ffmpeg_utils as ff


class FFmpegTests(unittest.TestCase):
    @patch.object(ff, "_check_tools")
    def test_cache_only_successful_unchanged_pair(self, check):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder, "ffmpeg.exe"))
            probe = Path(folder, "ffprobe.exe")
            Path(path).touch()
            probe.touch()
            check.side_effect = [False, True, True]
            self.assertFalse(ff.usable_ffmpeg(path))
            self.assertTrue(ff.usable_ffmpeg(path))
            self.assertTrue(ff.usable_ffmpeg(path))
            self.assertEqual(check.call_count, 2)
            probe.write_bytes(b"replacement")
            self.assertTrue(ff.usable_ffmpeg(path))
            self.assertEqual(check.call_count, 3)
            probe.unlink()
            self.assertFalse(ff.usable_ffmpeg(path))

    def test_tool_lookup_does_not_create_a_cache(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(
            os.environ, {"LOCALAPPDATA": folder, "XDG_DATA_HOME": folder}
        ), patch.object(ff.shutil, "which", return_value=None):
            self.assertIsNone(ff.find_ffmpeg())
            self.assertFalse(Path(folder, "ytd").exists())

    def test_extract_only_media_tools_from_each_platform_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for windows in (True, False):
                stage = root / ("windows" if windows else "linux")
                stage.mkdir()
                archive = root / "tools"
                names = [tool + (".exe" if windows else "") for tool in ("ffmpeg", "ffprobe")]
                with (zipfile.ZipFile(archive, "w") if windows else tarfile.open(archive, "w:xz")) as package:
                    for name in [f"release/bin/{n}" for n in names] + ["../unwanted"]:
                        if windows:
                            package.writestr(name, b"tool")
                        else:
                            member = tarfile.TarInfo(name)
                            member.size = 4
                            package.addfile(member, io.BytesIO(b"tool"))
                ff._extract_tools(archive, stage, names, windows)
                self.assertEqual(sorted(p.name for p in stage.iterdir()), names)
                self.assertFalse((root / "unwanted").exists())
                self.assertTrue(all((stage / name).read_bytes() == b"tool" for name in names))

    @patch.object(ff, "_tool_signature", return_value=(1,))
    @patch.object(ff.subprocess, "run")
    def test_probe_must_also_work(self, run, signature):
        run.side_effect = [subprocess.CompletedProcess([], 0, b"ffmpeg version 8"),
                           subprocess.CompletedProcess([], 1, b"ffprobe version 8")]
        self.assertFalse(ff.usable_ffmpeg("ffmpeg"))

    @patch.object(ff, "_tool_signature", return_value=(1,))
    @patch.object(ff.subprocess, "run")
    def test_reject_broken_executable(self, run, signature):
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
        find.assert_called_once()
