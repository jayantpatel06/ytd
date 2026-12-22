import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ytd.uninstall import linux_uninstall, uninstall


class UninstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.app = self.home / ".local/share/ytd"
        self.app.mkdir(parents=True)
        self.exe = self.app / "ytd"
        self.exe.touch()
        self.cmd = self.home / ".local/bin/ytd"
        self.cmd.parent.mkdir()
        self.enterContext(patch.dict(os.environ, {"XDG_DATA_HOME": str(self.home / "custom"),
                                                "ZDOTDIR": str(self.home)}))
        self.enterContext(patch("ytd.uninstall.shutil.which", return_value=None))

    def test_legacy_cleanup_preserves_media_and_foreign_files(self):
        (self.app / "keep.mp4").touch()
        (self.app / "launch.log").touch()
        desktop = self.home / "Desktop/ytd.desktop"
        menu = self.home / "custom/applications/ytd.desktop"
        for path in (desktop, menu):
            path.parent.mkdir(parents=True)
        desktop.write_text("Name=Other\nExec=other")
        menu.write_text(f'Name=YouTube Downloader\nExec="{self.cmd}" %U\n')
        self.cmd.write_text("someone else's command")
        rc = self.home / ".bashrc"
        rc.write_bytes(b'before\n# YouTube Downloader\nexport PATH="$HOME/.local/bin:$PATH"\nafter\n')
        zsh = self.home / ".zshrc"
        zsh.write_text('export PATH="$HOME/.local/bin:$PATH"\n')
        linux_uninstall(self.home, self.exe, yes=True)
        self.assertEqual(list(self.app.iterdir()), [self.app / "keep.mp4"])
        self.assertEqual(rc.read_bytes(), b"before\nafter\n")
        self.assertIn("PATH", zsh.read_text())
        self.assertTrue(desktop.exists())
        self.assertTrue(self.cmd.exists())
        self.assertFalse(menu.exists())

    def test_source_and_portable_cannot_remove_installed_app(self):
        with self.assertRaisesRegex(ValueError, "pip uninstall"):
            uninstall(True)
        with self.assertRaises(ValueError):
            linux_uninstall(self.home, self.home / "portable", yes=True)
        self.assertTrue(self.exe.exists())

    @patch("sys.stdin.isatty", return_value=True)
    @patch("builtins.input", return_value="n")
    def test_cancel(self, prompt, tty):
        linux_uninstall(self.home, self.exe)
        tty.assert_called_once()
        prompt.assert_called_once()
        self.assertTrue(self.exe.exists())
