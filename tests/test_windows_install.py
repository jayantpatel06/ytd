"""Exercise the compatibility command with fake Setup and no user changes."""

import hashlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(os.name == "nt", "Windows installer")
class WindowsInstallTests(unittest.TestCase):
    def test_verified_setup_only(self):
        with tempfile.TemporaryDirectory(prefix="YTD tests ") as folder:
            home = Path(folder)
            script = Path("install.ps1").read_text()
            script = script.replace("https://github.com/jayantpatel06/ytd/releases/latest/download",
                                    home.as_uri())
            self.assertNotIn("github.com", script)
            test = home / "install.ps1"
            for kind in ("broken", "failed", "success"):
                payload = b"setup" * 262144
                (home / "ytd-setup.exe").write_bytes(b"broken" if kind == "broken" else payload)
                (home / "ytd-setup.exe.sha256").write_text(hashlib.sha256(payload).hexdigest())
                code = 1 if kind == "failed" else 0
                mocks = """
function Start-Process {
    param($FilePath,$ArgumentList,[switch]$Wait,[switch]$PassThru,$WindowStyle)
    if (!$Wait -or $ArgumentList -notmatch 'VERYSILENT') { throw 'Expected Setup' }
    New-Item -Path "$env:LOCALAPPDATA\\ytd.exe" -ItemType File | Out-Null
    return @{ExitCode=CODE}
}
function Get-ItemProperty { return @{InstallLocation=$env:LOCALAPPDATA} }
"""
                test.write_text(mocks.replace("CODE", str(code)) + script)
                result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                    "-Command", "& ([scriptblock]::Create((Get-Content -Raw -LiteralPath "
                    '"$env:LOCALAPPDATA\\install.ps1")))'],
                    env=dict(os.environ, LOCALAPPDATA=folder, YTD_NO_LAUNCH="1"),
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode == 0, kind == "success", result.stderr)
                self.assertIn("100%", result.stdout)
                self.assertIn("Verifying Setup", result.stdout)
                if kind != "broken":
                    self.assertIn("50%", result.stdout)
                    self.assertIn("Installing YouTube Downloader", result.stdout)
                self.assertEqual((home / "ytd.exe").exists(), kind != "broken", result.stderr)
                (home / "ytd.exe").unlink(missing_ok=True)
