import hashlib
import io
import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from ytd import updater


class UpdateTests(TestCase):
    @patch.object(updater.sys, "frozen", True, create=True)
    @patch.object(updater.sys, "platform", "win32")
    @patch.object(updater.sys, "executable", "app/ytd.exe")
    @patch.object(updater.subprocess, "CREATE_NO_WINDOW", 0, create=True)
    @patch.object(updater.subprocess, "Popen")
    def test_windows_update_matches_layout(self, popen):
        for directory, asset in (("app/_internal", "ytd-setup.exe"), ("temp/_MEI", "ytd.exe")):
            with patch.object(updater.sys, "_MEIPASS", directory, create=True):
                self.assertEqual(updater.release_asset(), asset)
                with self.assertRaises(SystemExit):
                    updater.apply_update_and_restart("download.exe")
                script = popen.call_args.args[0][-1]
                self.assertEqual("/VERYSILENT" in script, asset == "ytd-setup.exe")
                self.assertEqual("[IO.File]::Replace" in script, asset == "ytd.exe")

    @patch.object(updater.sys, "frozen", True, create=True)
    @patch.object(updater.sys, "platform", "linux")
    @patch.object(updater.subprocess, "Popen", side_effect=OSError("cannot start"))
    def test_restore_after_failed_restart(self, popen):
        with tempfile.TemporaryDirectory() as folder:
            current, new = Path(folder, "app"), Path(folder, "new")
            current.write_bytes(b"old")
            new.write_bytes(b"new")
            with patch.object(updater.sys, "executable", str(current)), self.assertRaises(OSError):
                updater.apply_update_and_restart(str(new))
            self.assertEqual(current.read_bytes(), b"old")
            self.assertEqual(list(Path(folder).iterdir()), [current])

    @patch.object(updater.urllib.request, "urlopen")
    def test_ignore_bad_release_metadata(self, urlopen):
        callback = Mock()
        for tag in (None, "preview", "v100.0.0-rc1", "v2"):
            urlopen.return_value = io.BytesIO(json.dumps({"tag_name": tag}).encode())
            updater.check_for_updates_async("1.0.9", callback)
        callback.assert_not_called()

    @patch.object(updater.sys, "platform", "linux")
    @patch.object(updater.urllib.request, "urlopen")
    def test_only_matching_architecture(self, urlopen):
        digest = "a" * 64
        assets = [{"name": name, "browser_download_url": name, "digest": "sha256:" + digest}
                  for name in ("ytd.exe", "ytd-linux-aarch64", "ytd-linux-x86_64")]
        for arch in ("x86_64", "aarch64", "unsupported"):
            callback = Mock()
            urlopen.return_value = io.BytesIO(json.dumps(
                {"tag_name": "v1.0.10", "assets": assets}).encode())
            with patch.object(updater.platform, "machine", return_value=arch):
                updater.check_for_updates_async("1.0.9", callback)
            if arch == "unsupported":
                callback.assert_not_called()
            else:
                callback.assert_called_once_with("v1.0.10", "ytd-linux-" + arch, digest)

    @patch.object(updater.urllib.request, "urlopen")
    def test_verify_update_before_replacing(self, urlopen):
        with tempfile.TemporaryDirectory() as folder:
            current = Path(folder, "ytd")
            current.write_bytes(b"old")
            with patch.object(updater.sys, "executable", str(current)):
                for payload in (b"corrupt", b"new"):
                    data = io.BytesIO(payload)
                    data.headers = {}
                    urlopen.return_value = data
                    complete, error = Mock(), Mock()
                    updater.download_update_stream("https://example.com/ytd",
                        hashlib.sha256(b"new").hexdigest(), Mock(), complete, error)
                    self.assertEqual(current.read_bytes(), b"old")
                    if payload == b"corrupt":
                        error.assert_called_once()
                        complete.assert_not_called()
                        self.assertEqual(list(Path(folder).iterdir()), [current])
                    else:
                        error.assert_not_called()
                        self.assertEqual(Path(complete.call_args.args[0]).read_bytes(), b"new")

    @patch.object(updater.sys, "frozen", True, create=True)
    @patch.object(updater.sys, "platform", "linux")
    @patch.object(updater.subprocess, "Popen")
    def test_linux_restart(self, popen):
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder, "ytd"), Path(folder, "new")
            old.write_bytes(b"old")
            new.write_bytes(b"new")
            with patch.object(updater.sys, "executable", str(old)), self.assertRaises(SystemExit):
                updater.apply_update_and_restart(str(new))
            self.assertEqual(old.read_bytes(), b"new")
            self.assertEqual(popen.call_args.args[0], [str(old)])
