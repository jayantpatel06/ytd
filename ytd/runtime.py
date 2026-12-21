"""Runtime configuration shared by the packaged GUI and CLI."""

import os
from pathlib import Path
import shutil
import sys


def runtime_options():
    if not getattr(sys, "frozen", False):
        node = shutil.which("node")
        return {"js_runtimes": {"deno": {}, "node": {"path": node}}} if node else {}
    node = Path(sys._MEIPASS, "node.exe" if os.name == "nt" else "node")
    return {"js_runtimes": {"node": {"path": str(node)}}}


def check_bundle():
    """Exercise the packaged dependencies without downloading a video."""
    from ytd.gui import run_gui
    import yt_dlp_ejs
    from yt_dlp import YoutubeDL
    from yt_dlp.postprocessor.ffmpeg import FFmpegPostProcessor
    from ytd.ffmpeg_utils import find_ffmpeg

    ffmpeg = find_ffmpeg()
    if not getattr(sys, "frozen", False):
        raise RuntimeError("--check-bundle requires a standalone build")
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
