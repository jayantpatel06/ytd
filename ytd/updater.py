"""Download the release asset for the running application and restart it."""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from http.client import HTTPException
from pathlib import Path

REPO_API_URL = "https://api.github.com/repos/jayantpatel06/ytd/releases/latest"


def release_asset():
    if sys.platform == "win32":
        if (getattr(sys, "frozen", False) and
                Path(sys._MEIPASS) == Path(sys.executable).parent / "_internal"):
            return "ytd-setup.exe"
        return "ytd.exe"
    if sys.platform.startswith("linux"):
        return {"x86_64": "ytd-linux-x86_64", "aarch64": "ytd-linux-aarch64",
                "amd64": "ytd-linux-x86_64", "arm64": "ytd-linux-aarch64"}.get(
            platform.machine().lower())
    return None


def parse_version(tag):
    if not isinstance(tag, str) or not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Invalid release version")
    return tuple(map(int, tag.removeprefix("v").split(".")))


def check_for_updates_async(current_version, on_update_found):
    name = release_asset()
    if not name:
        return
    try:
        req = urllib.request.Request(REPO_API_URL, headers={"User-Agent": "ytd-app"})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.load(response)
        tag = data["tag_name"]
        if parse_version(tag) <= parse_version(current_version):
            return
        for asset in data["assets"]:
            if not isinstance(asset, dict):
                continue
            digest = asset.get("digest") or ""
            if asset.get("name") == name and re.fullmatch("sha256:[a-f0-9]{64}", digest):
                on_update_found(tag, asset["browser_download_url"], digest[7:])
                return
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        # An offline or rate-limited update check should not interrupt the user.
        return


def download_update_stream(download_url, expected_hash, progress_callback, on_complete, on_error):
    path = None
    try:
        req = urllib.request.Request(download_url, headers={"User-Agent": "ytd-updater"})
        digest = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=60) as resp, tempfile.NamedTemporaryFile(
            dir=None if release_asset() == "ytd-setup.exe" else os.path.dirname(sys.executable),
            prefix=".ytd-update-",
            suffix=".exe" if sys.platform == "win32" else "", delete=False
        ) as out:
            path = out.name
            size = int(resp.headers.get("content-length", 0))
            while chunk := resp.read(65536):
                digest.update(chunk)
                out.write(chunk)
                if size:
                    progress_callback(min(out.tell() / size * 100, 99.9))
        if (size and os.path.getsize(path) != size) or digest.hexdigest() != expected_hash:
            raise ValueError("Update checksum mismatch")
        if sys.platform.startswith("linux"):
            os.chmod(path, 0o755)
        progress_callback(100.0)
        on_complete(path)
    except Exception as exc:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
        on_error(str(exc))


def apply_update_and_restart(temp_exe_path):
    if not getattr(sys, "frozen", False):
        return
    current = os.path.abspath(sys.executable)
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    if sys.platform == "win32":
        # Wait for both the GUI and PyInstaller's parent process to release the file.
        env.update(YTD_NEW=temp_exe_path, YTD_CURRENT=current)
        script = """
        $updated = $false
        for ($i=0; $i -lt 60; $i++) {
            Start-Sleep -Milliseconds 500
            try {
                [IO.File]::Replace($env:YTD_NEW, $env:YTD_CURRENT, "$env:YTD_NEW.bak")
                $updated = $true
                break
            } catch {}
        }
        if (!$updated) {
            Remove-Item -LiteralPath $env:YTD_NEW -ErrorAction SilentlyContinue
            (New-Object -ComObject WScript.Shell).Popup(
                'Could not replace YTD. Close other copies and try again.', 0, 'Update failed', 16)
        }
        try {
            Start-Process -FilePath $env:YTD_CURRENT -ErrorAction Stop
            if ($updated) { Remove-Item -LiteralPath "$env:YTD_NEW.bak" -ErrorAction SilentlyContinue }
        } catch {
            if ($updated) {
                [IO.File]::Replace("$env:YTD_NEW.bak", $env:YTD_CURRENT, $env:YTD_NEW)
                Remove-Item -LiteralPath $env:YTD_NEW -ErrorAction SilentlyContinue
                Start-Process -FilePath $env:YTD_CURRENT
            }
        }
        """
        if release_asset() == "ytd-setup.exe":
            env["YTD_PID"] = str(os.getpid())
            script = """
            try {
                $app = Get-Process -Id $env:YTD_PID -ErrorAction SilentlyContinue
                if ($app -and !$app.WaitForExit(30000)) { throw 'YTD is still running' }
                $dir = Split-Path -Parent $env:YTD_CURRENT
                $argsList = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR="' + $dir + '"'
                $setup = Start-Process -FilePath $env:YTD_NEW -ArgumentList $argsList -Wait -PassThru -ErrorAction Stop
                if ($setup.ExitCode -ne 0) { throw 'Setup failed' }
            } catch {
                (New-Object -ComObject WScript.Shell).Popup(
                    'Close other copies and run Windows Setup to update YTD.', 0, 'Update failed', 16)
            } finally {
                Remove-Item -LiteralPath $env:YTD_NEW -ErrorAction SilentlyContinue
            }
            Start-Process -FilePath $env:YTD_CURRENT
            """
        subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                         env=env, creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True)
    elif sys.platform.startswith("linux"):
        with tempfile.TemporaryDirectory(dir=os.path.dirname(current)) as tmp:
            backup = os.path.join(tmp, "previous")
            try:
                os.link(current, backup)
            except OSError:
                shutil.copy2(current, backup)
            os.replace(temp_exe_path, current)
            try:
                subprocess.Popen([current], env=env, start_new_session=True)
            except OSError:
                os.replace(backup, current)
                raise
    else:
        return
    sys.exit(0)
