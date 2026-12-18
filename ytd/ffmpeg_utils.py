"""
ytd/ffmpeg_utils.py — Detection and automated resolution for ffmpeg.
"""

import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile


def get_ffmpeg_bin_name() -> str:
    """Return platform executable name for ffmpeg."""
    return "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"


def get_appdata_ffmpeg_dir() -> str:
    """Return local application data directory for cached ffmpeg binary."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        target_dir = os.path.join(base, "ytd", "bin")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        target_dir = os.path.join(base, "ytd", "bin")
    os.makedirs(target_dir, exist_ok=True)
    return target_dir


def usable_ffmpeg(path: str) -> bool:
    """Check the same command yt-dlp uses before selecting separate streams."""
    if not os.path.isfile(path):
        return False
    try:
        result = subprocess.run(
            [path, "-bsfs"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and b"ffmpeg version " in result.stdout


def find_ffmpeg() -> str | None:
    """Skip broken bundles and partial downloads before trying the system copy."""
    name = get_ffmpeg_bin_name()
    if getattr(sys, "frozen", False):
        for folder in (getattr(sys, "_MEIPASS", None), os.path.dirname(sys.executable)):
            if folder:
                candidate = os.path.join(folder, name)
                if usable_ffmpeg(candidate):
                    return candidate

    try:
        cached = os.path.join(get_appdata_ffmpeg_dir(), name)
        if usable_ffmpeg(cached):
            return cached
    except OSError:
        pass

    found = shutil.which("ffmpeg")
    if found and usable_ffmpeg(found):
        return os.path.abspath(found)
    return None


def download_ffmpeg_if_missing(status_callback=None) -> str | None:
    """
    Download a standalone static ffmpeg binary for Windows or Linux if missing.
    Returns path to ffmpeg executable or None on failure.
    """
    existing = find_ffmpeg()
    if existing:
        return existing

    try:
        target_dir = get_appdata_ffmpeg_dir()
    except OSError:
        return None
    bin_name = get_ffmpeg_bin_name()
    target_bin = os.path.join(target_dir, bin_name)
    headers = {"User-Agent": "Mozilla/5.0 ytd"}

    # 1. Windows (x64)
    if sys.platform == "win32":
        url = "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
        zip_path = os.path.join(target_dir, "ffmpeg.zip")

        if status_callback:
            status_callback("Setting up media engine (first time only)...")

        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=45) as response, open(zip_path, "wb") as out_file:
                shutil.copyfileobj(response, out_file)

            with zipfile.ZipFile(zip_path, "r") as z:
                for member in z.namelist():
                    if os.path.basename(member).lower() == "ffmpeg.exe":
                        with z.open(member) as source, open(target_bin, "wb") as target:
                            shutil.copyfileobj(source, target)
                        break

            if usable_ffmpeg(target_bin):
                return target_bin
        except Exception as exc:
            print(f"[ytd] Automatic ffmpeg resolution skipped: {exc}", file=sys.stderr)
        finally:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except OSError:
                    pass

    # 2. Linux (x86_64 or aarch64)
    elif sys.platform.startswith("linux"):
        machine = platform.machine().lower()
        if machine in ("x86_64", "amd64"):
            url = "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz"
        elif machine in ("aarch64", "arm64"):
            url = "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linuxarm64-gpl.tar.xz"
        else:
            return None

        archive_path = os.path.join(target_dir, "ffmpeg.tar.xz")

        if status_callback:
            status_callback("Setting up media engine (first time only)...")

        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as response, open(archive_path, "wb") as out_file:
                shutil.copyfileobj(response, out_file)

            with tarfile.open(archive_path, "r:xz") as tar:
                for member in tar.getmembers():
                    if os.path.basename(member.name) == "ffmpeg" and member.isfile():
                        extracted_f = tar.extractfile(member)
                        if extracted_f:
                            with open(target_bin, "wb") as target:
                                shutil.copyfileobj(extracted_f, target)
                            os.chmod(target_bin, 0o755)
                        break

            if usable_ffmpeg(target_bin):
                return target_bin
        except Exception as exc:
            print(f"[ytd] Automatic ffmpeg resolution skipped: {exc}", file=sys.stderr)
        finally:
            if os.path.exists(archive_path):
                try:
                    os.remove(archive_path)
                except OSError:
                    pass

    return None
