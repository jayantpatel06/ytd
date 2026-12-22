"""Exercise a packaged CLI or installed console script using local DASH media."""

import os
import shutil
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread


def tool(name):
    bundled = Path("assets", name + (".exe" if os.name == "nt" else ""))
    return str(bundled.resolve()) if bundled.exists() else shutil.which(name)


def run(executable, home, source=False):
    subprocess.run([
        tool("ffmpeg"), "-loglevel", "error",
        "-f", "lavfi", "-i", "color=size=320x240:duration=1",
        "-f", "lavfi", "-i", "sine=duration=1",
        "-c:v", "libx264", "-c:a", "aac", "-f", "dash", "sample.mpd",
    ], cwd=home, check=True, timeout=60)
    system = os.path.join(os.environ["SYSTEMROOT"], "System32") if os.name == "nt" else ""
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), LOCALAPPDATA=str(home),
               XDG_DATA_HOME=str(home), PATH=os.environ["PATH"] if source else system,
               NO_PROXY="127.0.0.1", no_proxy="127.0.0.1", PYTHONPATH="")
    out = home / "100% clips 日本語"

    def invoke(*args, success=True):
        result = subprocess.run([executable, *args], cwd=home, env=env, capture_output=True, timeout=150)
        if (result.returncode == 0) != success or b"Traceback" in result.stderr:
            raise AssertionError((args, result.returncode, result.stdout[-1000:], result.stderr[-1500:]))
        return result

    if b"ytd " not in invoke("--version").stdout:
        raise AssertionError("Missing version on redirected stdout")
    if b"usage:" not in invoke("--quality", "8K", success=False).stderr:
        raise AssertionError("Missing CLI usage error")
    if b"HTTP" not in invoke("invalid", success=False).stderr:
        raise AssertionError("Missing error on redirected stderr")
    handler = partial(SimpleHTTPRequestHandler, directory=str(home))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            link = f"http://127.0.0.1:{server.server_port}/sample.mpd"
            invoke("-o", str(home / "sample.mpd"), link, success=False)
            invoke("-o", str(out), link)
            video, = out.glob("*.mp4")
            original = video.read_bytes()
            invoke("-o", str(out), "-a", link)
            invoke("-o", str(out), link)
            if video.read_bytes() != original:
                raise AssertionError("Existing video changed during conversion or repeat download")
            for name in ("first.mp4", "second.mp4"):
                (home / name).write_bytes(original)
            (home / "playlist.html").write_text(
                '<html><head><title>Media</title></head><body>'
                '<video src="first.mp4" controls></video>'
                '<video src="second.mp4" controls></video></body></html>', encoding="utf-8")
            playlist = home / "playlist"
            invoke("--playlist", "-o", str(playlist),
                   f"http://127.0.0.1:{server.server_port}/playlist.html")
            files = list(playlist.glob("*.mp4"))
            if len(files) != 2 or not all(file.read_bytes() == original for file in files):
                raise AssertionError("Playlist did not save both media files intact")
        finally:
            server.shutdown()
    audio, = out.glob("*.mp3")
    codec = subprocess.check_output([
        tool("ffprobe"), "-v", "error", "-show_entries", "stream=codec_name",
        "-of", "csv=p=0", str(audio),
    ], text=True, timeout=30)
    if codec.strip() != "mp3":
        raise AssertionError(f"Expected MP3, got {codec}")
    streams = subprocess.check_output([
        tool("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type",
        "-of", "csv=p=0", str(video),
    ], text=True, timeout=30)
    if set(streams.split()) != {"video", "audio"}:
        raise RuntimeError(f"Expected merged video and audio, got {streams}")
    print("CLI errors, merge, audio conversion, repeat download and playlist passed.")


if __name__ == "__main__":
    source = "--source" in sys.argv
    executable = shutil.which("ytd") if source else sys.argv[1]
    with TemporaryDirectory() as folder:
        run(str(Path(executable).resolve()), Path(folder), source=source)
