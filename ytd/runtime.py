"""Runtime configuration shared by the packaged GUI and CLI."""

import os
from pathlib import Path
import subprocess
import sys


def runtime_options():
    if not getattr(sys, "frozen", False):
        return {}
    node = Path(sys._MEIPASS, "node.exe" if os.name == "nt" else "node")
    return {"js_runtimes": {"node": {"path": str(node)}}}


def check_bundle():
    """Exercise the packaged dependencies without downloading a video."""
    import customtkinter
    import yt_dlp_ejs
    from yt_dlp import YoutubeDL
    from yt_dlp.postprocessor.ffmpeg import FFmpegPostProcessor
    from ytd.ffmpeg_utils import find_ffmpeg

    ffmpeg = find_ffmpeg()
    if not ffmpeg or Path(ffmpeg).parent != Path(sys._MEIPASS):
        raise RuntimeError("Bundled FFmpeg is unavailable")
    opts = runtime_options()
    subprocess.run([opts["js_runtimes"]["node"]["path"], "--version"],
                   check=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    with YoutubeDL(dict(opts, ffmpeg_location=ffmpeg, quiet=True)) as ydl:
        proc = FFmpegPostProcessor(ydl)
        if not (proc.available and proc.probe_available and yt_dlp_ejs.version):
            raise RuntimeError("Missing media processing dependencies")
    root = customtkinter.CTk()
    root.withdraw()
    root.update_idletasks()
    root.destroy()
