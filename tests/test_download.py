import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from yt_dlp import YoutubeDL

from ytd.download import download, download_options, normalize_url, prepare_destination
from ytd.runtime import get_default_download_dir, runtime_options


class DownloadTests(unittest.TestCase):
    @patch("sys.platform", "linux")
    def test_xdg_downloads_folder(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"XDG_CONFIG_HOME": folder}):
            config = Path(folder, "user-dirs.dirs")
            config.write_text('XDG_DOWNLOAD_DIR="$HOME/My Videos"\n', encoding="utf-8")
            self.assertEqual(Path(get_default_download_dir()), Path.home() / "My Videos")
            config.write_text('XDG_DOWNLOAD_DIR="relative"\n', encoding="utf-8")
            self.assertEqual(Path(get_default_download_dir()), Path.home() / "Downloads")

    def test_windows_installer_version_matches_app(self):
        from ytd import __version__

        installer = Path("installer.iss").read_text(encoding="utf-8")
        self.assertIn(f'#define MyAppVersion "{__version__}"', installer.splitlines())

    def test_pasted_links(self):
        self.assertEqual(normalize_url('  "youtu.be/abc?t=12"  '), "https://youtu.be/abc?t=12")
        self.assertEqual(normalize_url("<HTTP://localhost:8000/x>"), "http://localhost:8000/x")
        self.assertEqual(normalize_url("https://[::1]/x"), "https://[::1]/x")
        for text in ("", " ", "abc", "some text.example", "http://", "ftp://a.b",
                     "http://a:99999", "file:///x.mp4", "https://[bad", "https://a\nb",
                     "https://user:password@a.b", r"C:\media.mp4", "a..b"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                normalize_url(text)

    def test_preflight_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            existing = Path(folder, ".ytd_test_write")
            existing.write_bytes(b"keep")
            self.assertEqual(prepare_destination(folder), Path(folder))
            self.assertEqual(list(Path(folder).iterdir()), [existing])
            self.assertEqual(existing.read_bytes(), b"keep")
            with self.assertRaisesRegex(ValueError, "Cannot write"):
                prepare_destination(existing)

    def test_long_multibyte_titles_duplicate_titles_and_literal_folder(self):
        folder = Path.cwd() / ("long" * 43) / "100% new %(title)s 日本語"
        if os.name != "nt":
            folder /= "videos:2026"
        opts = download_options(folder, "360", False, True, None)
        self.assertFalse(opts["noplaylist"])
        self.assertNotIn("+", opts["format"])
        self.assertFalse(opts["skip_unavailable_fragments"])
        with YoutubeDL(opts) as ydl:
            def filename(id_):
                return Path(ydl.prepare_filename({"title": "😀" * 180, "id": id_, "ext": "mp4"}))
            file = filename("a")
            self.assertNotEqual(file, filename("b"))
            self.assertEqual(file.parent, folder)
            self.assertLess(len(file.name.encode()), 220)

    def test_audio_requires_conversion_tools_and_separate_input(self):
        with self.assertRaisesRegex(RuntimeError, "FFprobe"):
            download_options(Path.cwd(), "720", True, False, None)
        video = download_options(Path.cwd(), "720", False, False, "ffmpeg")
        audio = download_options(Path.cwd(), "720", True, False, "ffmpeg")
        self.assertNotEqual(video["outtmpl"], audio["outtmpl"])
        self.assertEqual(audio["final_ext"], "mp3")
        self.assertTrue(video["noplaylist"])
        self.assertFalse(video["overwrites"])

    @patch("ytd.download.download_ffmpeg_if_missing", return_value="ffmpeg")
    @patch("ytd.download.YoutubeDL")
    def test_failure_empty_playlist_and_cancel(self, ydl, tools):
        with tempfile.TemporaryDirectory() as folder:
            args = ("example.com/v", folder, "1080", False, True)
            with self.assertRaises(InterruptedError):
                download(*args, cancelled=lambda: True)
            ydl.assert_not_called()
            tools.assert_not_called()
            for code in (0, 1):
                ydl.return_value.__enter__.return_value.download.return_value = code
                with self.assertRaisesRegex(RuntimeError, "incomplete"):
                    download(*args)

    @patch("ytd.runtime.shutil.which", return_value="/usr/bin/node")
    def test_source_enables_installed_node(self, which):
        self.assertEqual(runtime_options()["js_runtimes"]["node"]["path"], "/usr/bin/node")

    def test_quality_ceiling_and_fallback(self):
        opts = download_options(Path.cwd(), "720", False, False, None)
        with YoutubeDL(opts) as ydl:
            select = ydl.build_format_selector(opts["format"])
            def formats(*heights):
                return list(select({"formats": [
                    {"height": h, "vcodec": "avc1", "acodec": "aac", "ext": "mp4"}
                    for h in heights], "incomplete_formats": False}))
            self.assertEqual(formats(480, 1080)[0]["height"], 480)
            self.assertFalse(formats(1080))
            self.assertTrue(formats(None))

    def test_different_video_heights_use_distinct_files(self):
        opts = download_options(Path.cwd(), "1080", False, False, None)
        with YoutubeDL(opts) as ydl:
            info = {"title": "same", "id": "same", "ext": "mp4"}
            self.assertNotEqual(ydl.prepare_filename(dict(info, height=360)),
                                ydl.prepare_filename(dict(info, height=1080)))
