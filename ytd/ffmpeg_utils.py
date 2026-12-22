"""
ytd/ffmpeg_utils.py — Detection and automated resolution for ffmpeg.
"""

import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.request
import zipfile
from pathlib import Path


def get_ffmpeg_bin_name() -> str:
    """Return platform executable name for ffmpeg."""
    return "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"


def get_appdata_ffmpeg_dir() -> str:
    """Return local application data directory for cached ffmpeg binary."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "ytd", "bin")


_probe_lock = threading.Lock()
_verified_pair = None


def _tool_signature(path):
    info = os.stat(path)
    return (info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns)


def usable_ffmpeg(path: str) -> bool:
    """Require both programs in the same directory, just like yt-dlp."""
    global _verified_pair
    probe = Path(path).with_name("ffprobe" + Path(path).suffix)
    with _probe_lock:
        try:
            signature = (path, _tool_signature(path), _tool_signature(probe))
        except OSError:
            return False
        if signature == _verified_pair:
            return True
        if not _check_tools(path, probe):
            return False
        _verified_pair = signature
        return True


def _check_tools(path, probe):
    for program, banner in ((path, b"ffmpeg version "), (probe, b"ffprobe version ")):
        try:
            result = subprocess.run(
                [program, "-bsfs"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, timeout=10,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        if result.returncode or banner not in result.stdout:
            return False
    return True


def find_ffmpeg() -> str | None:
    """Skip broken bundles and partial downloads before trying the system copy."""
    name = get_ffmpeg_bin_name()
    if getattr(sys, "frozen", False):
        candidate = os.path.join(sys._MEIPASS, name)
        if usable_ffmpeg(candidate):
            return candidate

    cached = os.path.join(get_appdata_ffmpeg_dir(), name)
    if usable_ffmpeg(cached):
        return cached

    found = shutil.which("ffmpeg")
    if found and usable_ffmpeg(found):
        return os.path.abspath(found)
    return None


def _extract_tools(archive, stage, names, windows):
    """Copy only the two expected regular files, ignoring archive paths."""
    opener = zipfile.ZipFile if windows else tarfile.open
    with opener(archive, "r" if windows else "r:xz") as package:
        for member in package.infolist() if windows else package:
            if not windows and not member.isfile():
                continue
            name = Path(member.filename if windows else member.name).name
            if name not in names:
                continue
            source = package.open(member) if windows else package.extractfile(member)
            with source, (stage / name).open("xb") as out:
                shutil.copyfileobj(source, out)
            (stage / name).chmod(0o755)


def download_ffmpeg_if_missing(status_callback=None) -> str | None:
    existing = find_ffmpeg()
    if existing:
        return existing

    windows = sys.platform == "win32"
    machine = platform.machine().lower()
    if windows and machine in ("amd64", "x86_64", "arm64"):
        asset = "win64-gpl.zip"
    elif sys.platform.startswith("linux") and machine in ("x86_64", "amd64"):
        asset = "linux64-gpl.tar.xz"
    elif sys.platform.startswith("linux") and machine in ("aarch64", "arm64"):
        asset = "linuxarm64-gpl.tar.xz"
    else:
        return None

    url = ("https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
           f"ffmpeg-master-latest-{asset}")
    names = ("ffprobe.exe" if windows else "ffprobe", get_ffmpeg_bin_name())
    if status_callback:
        status_callback("Setting up FFmpeg and FFprobe...")
    try:
        cache = Path(get_appdata_ffmpeg_dir())
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            stage = Path(tmp)
            archive = stage / asset
            req = urllib.request.Request(url, headers={"User-Agent": "ytd"})
            with urllib.request.urlopen(req, timeout=60) as response, archive.open("wb") as out:
                shutil.copyfileobj(response, out)
            _extract_tools(archive, stage, names, windows)
            if usable_ffmpeg(str(stage / names[1])):
                for name in names:
                    os.replace(stage / name, cache / name)
                return str(cache / names[1])
    except Exception as exc:
        print(f"[ytd] Automatic FFmpeg setup failed: {exc}", file=sys.stderr)
    return None
