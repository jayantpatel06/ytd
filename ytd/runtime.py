"""Runtime configuration shared by the packaged GUI and CLI."""

import os
import shutil
import sys
from pathlib import Path


def get_default_download_dir() -> str:
    """Return user's standard Downloads folder across Windows, Linux, and macOS."""
    if sys.platform == "win32":
        try:
            import winreg
            sub_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
                val, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
                expanded = os.path.expandvars(val)
                if os.path.isabs(expanded):
                    return os.path.abspath(expanded)
        except (OSError, TypeError, ValueError):
            pass

    if sys.platform.startswith("linux"):
        xdg_config = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
        user_dirs_file = os.path.join(xdg_config, "user-dirs.dirs")
        if os.path.isfile(user_dirs_file):
            try:
                with open(user_dirs_file, encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("XDG_DOWNLOAD_DIR="):
                            val = line.split("=", 1)[1].strip("\"'")
                            val = val.replace("$HOME", os.path.expanduser("~"))
                            if os.path.isabs(val):
                                return os.path.abspath(val)
            except OSError:
                pass

    return os.path.join(os.path.expanduser("~"), "Downloads")


def runtime_options():
    if not getattr(sys, "frozen", False):
        node = shutil.which("node")
        return {"js_runtimes": {"deno": {}, "node": {"path": node}}} if node else {}
    node = Path(sys._MEIPASS, "node.exe" if os.name == "nt" else "node")
    return {"js_runtimes": {"node": {"path": str(node)}}}


def check_bundle():
    """Exercise the packaged dependencies without downloading a video."""
    import yt_dlp_ejs
    from yt_dlp import YoutubeDL
    from yt_dlp.postprocessor.ffmpeg import FFmpegPostProcessor

    from ytd.ffmpeg_utils import find_ffmpeg
    from ytd.gui import run_gui

    ffmpeg = find_ffmpeg()
    if not ffmpeg or Path(ffmpeg).parent != Path(sys._MEIPASS):
        raise RuntimeError("Bundled FFmpeg is unavailable")
    opts = runtime_options()
    for name in ("core.min.js", "lib.min.js"):
        script = Path(yt_dlp_ejs.__file__).parent / "yt" / "solver" / name
        if not script.is_file() or not script.stat().st_size:
            raise RuntimeError(f"Missing bundled script: {name}")
    with YoutubeDL(dict(opts, ffmpeg_location=ffmpeg, quiet=True)) as ydl:
        proc = FFmpegPostProcessor(ydl)
        node = ydl._js_runtimes["node"].info
        if not node or not node.supported or Path(node.path).parent != Path(sys._MEIPASS):
            raise RuntimeError("Bundled Node.js is unavailable or unsupported")
        if not (proc.available and proc.probe_available and yt_dlp_ejs.version):
            raise RuntimeError("Missing media processing dependencies")
    run_gui(check=True)
    print("Bundled tools and GUI passed.")
