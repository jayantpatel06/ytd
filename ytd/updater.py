"""Download the release asset for the running application and restart it."""

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import urllib.request

REPO_API_URL = "https://api.github.com/repos/jayantpatel06/ytd/releases/latest"


def release_asset():
    if sys.platform == "win32":
        return "ytd.exe"
    if sys.platform.startswith("linux"):
        return {"x86_64": "ytd-linux-x86_64", "aarch64": "ytd-linux-aarch64"}.get(
            platform.machine().lower())
    return None


def parse_version(tag):
    return tuple(map(int, tag.lstrip("v").split(".")))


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
            digest = asset.get("digest") or ""
            if asset["name"] == name and re.fullmatch("sha256:[a-f0-9]{64}", digest):
                on_update_found(tag, asset["browser_download_url"], digest[7:])
                return
    except (OSError, ValueError, KeyError, TypeError):
        # An offline or rate-limited update check should not interrupt the user.
        return


def download_update_stream(download_url, expected_hash, progress_callback, on_complete, on_error):
    path = None
    try:
        req = urllib.request.Request(download_url, headers={"User-Agent": "ytd-updater"})
        digest = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=60) as resp, tempfile.NamedTemporaryFile(
            dir=os.path.dirname(sys.executable), prefix=".ytd-update-", delete=False
        ) as out:
            path = out.name
            size = int(resp.headers.get("content-length", 0))
            while chunk := resp.read(65536):
                digest.update(chunk)
                out.write(chunk)
                if size:
                    progress_callback(min(out.tell() / size * 100, 99.9))
        if digest.hexdigest() != expected_hash:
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
        for ($i=0; $i -lt 60; $i++) {
            Start-Sleep -Milliseconds 500
            try {
                [IO.File]::Replace($env:YTD_NEW, $env:YTD_CURRENT, "$env:YTD_NEW.bak")
                Remove-Item -LiteralPath "$env:YTD_NEW.bak" -ErrorAction SilentlyContinue
                break
            } catch {}
        }
        Start-Process -FilePath $env:YTD_CURRENT
        """
        subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                         env=env, creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True)
    elif sys.platform.startswith("linux"):
        os.replace(temp_exe_path, current)
        subprocess.Popen([current], env=env, start_new_session=True)
    else:
        return
    sys.exit(0)
