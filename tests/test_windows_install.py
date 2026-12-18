"""Run the installer against local files with no access to user shortcuts or PATH."""

import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.name == "nt", "Windows installer")
class WindowsInstallTests(unittest.TestCase):
    def test_install_and_repair(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            exe = home / "Programs/YTD/ytd.exe"
            script = Path("install.ps1").read_text()
            script = script.replace('https://github.com/jayantpatel06/ytd/releases/latest/download',
                                    home.as_uri())
            script = script.replace('Invoke-WebRequest -Uri "$base/ytd.exe" -UseBasicParsing',
                                    'Copy-Item -LiteralPath "$env:LOCALAPPDATA\\fixture"').replace(
                                        '-OutFile $stage', '-Destination $stage')
            script = script.replace('[Environment]::GetFolderPath($folder)', '$env:LOCALAPPDATA')
            script = script.replace('"Path", "User"', '"Path", "Process"').replace(
                '.Trim(";"), "User"', '.Trim(";"), "Process"')
            self.assertNotIn('"User"', script)
            self.assertNotIn('GetFolderPath', script)
            self.assertNotIn('Invoke-WebRequest', script)
            test = home / "install.ps1"
            test.write_text(script)
            for payload in (b"first", b"second", b"broken"):
                (home / "fixture").write_bytes(payload)
                if payload != b"broken":
                    (home / "ytd.exe.sha256").write_text(hashlib.sha256(payload).hexdigest())
                result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                    "-Command", "& ([scriptblock]::Create((Get-Content -Raw -LiteralPath "
                    '"$env:LOCALAPPDATA\\install.ps1")))'],
                    env=dict(os.environ, LOCALAPPDATA=folder, YTD_NO_LAUNCH="1"),
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode == 0, payload != b"broken", result.stderr)
                self.assertEqual(exe.read_bytes(), b"second" if payload == b"broken" else payload)
                self.assertTrue((home / "YouTube Downloader.lnk").exists())
                self.assertEqual(list(exe.parent.iterdir()), [exe])
