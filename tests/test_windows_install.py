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
            script = script.replace('Invoke-WebRequest -Uri "$base/ytd-setup.exe" -UseBasicParsing -OutFile',
                                    'Copy-Item -LiteralPath "$env:LOCALAPPDATA\\fixture" -Destination')
            self.assertNotIn("Invoke-WebRequest", script)
            self.assertNotIn("github.com", script)
            test = home / "install.ps1"
            for kind in ("broken", "failed", "success"):
                (home / "fixture").write_bytes(b"broken" if kind == "broken" else b"setup")
                (home / "ytd-setup.exe.sha256").write_text(hashlib.sha256(b"setup").hexdigest())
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
                self.assertEqual((home / "ytd.exe").exists(), kind != "broken", result.stderr)
                (home / "ytd.exe").unlink(missing_ok=True)
