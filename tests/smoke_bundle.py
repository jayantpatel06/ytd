"""Verify that the packaged CLI can merge a local DASH video on a clean PATH."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread


def tool(name):
    bundled = Path("assets", name + (".exe" if os.name == "nt" else ""))
    return str(bundled.resolve()) if bundled.exists() else shutil.which(name)


def run(executable, home):
    subprocess.run([
        tool("ffmpeg"), "-loglevel", "error",
        "-f", "lavfi", "-i", "color=size=320x240:duration=1",
        "-f", "lavfi", "-i", "sine=duration=1",
        "-c:v", "libx264", "-c:a", "aac", "-f", "dash", "sample.mpd",
    ], cwd=home, check=True, timeout=60)
    # Suppress first-run shortcut creation and keep the system tools off PATH.
    (home / "Desktop").mkdir()
    (home / "Desktop/YouTube Downloader.lnk").touch()
    system = os.path.join(os.environ["SystemRoot"], "System32") if os.name == "nt" else ""
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), LOCALAPPDATA=str(home),
               XDG_DATA_HOME=str(home), PATH=system, NO_PROXY="127.0.0.1")
    handler = partial(SimpleHTTPRequestHandler, directory=str(home))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run([
                executable, "-o", str(home / "out"),
                f"http://127.0.0.1:{server.server_port}/sample.mpd",
            ], env=env, check=True, timeout=150)
        finally:
            server.shutdown()
    video, = (home / "out").glob("*.mp4")
    streams = subprocess.check_output([
        tool("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type",
        "-of", "csv=p=0", str(video),
    ], text=True)
    if set(streams.split()) != {"video", "audio"}:
        raise RuntimeError(f"Expected merged video and audio, got {streams}")
    print("Standalone merge passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        run(str(Path(sys.argv[1]).resolve()), Path(folder))
