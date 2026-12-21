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
        with tempfile.TemporaryDirectory(prefix="YTD tests ") as folder:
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
            probe = 'Start-Process -FilePath $stage -ArgumentList "--version" -PassThru -WindowStyle Hidden'
            self.assertIn(probe, script)
            for payload in (b"first", b"second", b"broken", b"incompatible"):
                # Fixtures are text. Substitute a harmless process for the staged EXE.
                code = 1 if payload == b"incompatible" else 0
                test.write_text(script.replace(probe,
                    f'Start-Process -FilePath powershell.exe -ArgumentList "-NoProfile -Command exit {code}" '
                    '-PassThru -WindowStyle Hidden'))
                (home / "fixture").write_bytes(payload)
                if payload != b"broken":
                    (home / "ytd.exe.sha256").write_text(hashlib.sha256(payload).hexdigest())
                result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                    "-Command", "& ([scriptblock]::Create((Get-Content -Raw -LiteralPath "
                    '"$env:LOCALAPPDATA\\install.ps1")))'],
                    env=dict(os.environ, LOCALAPPDATA=folder, YTD_NO_LAUNCH="1"),
                    capture_output=True, text=True, timeout=30)
                success = payload in (b"first", b"second")
                self.assertEqual(result.returncode == 0, success, result.stderr)
                self.assertEqual(exe.read_bytes(), payload if success else b"second")
                self.assertTrue((home / "YouTube Downloader.lnk").exists())
                self.assertEqual(list(exe.parent.iterdir()), [exe])
