"""Download policy shared by the desktop and command-line interfaces."""

import importlib
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from ytd.ffmpeg_utils import download_ffmpeg_if_missing, find_ffmpeg
from ytd.runtime import runtime_options


def warm_up():
    """Prepare local dependencies after the window opens, without network access."""
    importlib.import_module("yt_dlp")
    find_ffmpeg()


def normalize_url(value):
    url = value.strip().strip('"\'<>').strip()
    invalid = "Enter one valid HTTP or HTTPS video or playlist link."
    if not url or any(c.isspace() or ord(c) < 32 for c in url) or "\\" in url:
        raise ValueError(invalid)
    implicit = "://" not in url
    if implicit:
        url = "https://" + url.removeprefix("//")
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        raise ValueError(invalid) from None
    if (parsed.scheme not in ("http", "https") or not host or port == 0
            or parsed.username is not None or host.startswith(".") or ".." in host
            or (implicit and "." not in host and ":" not in host and host != "localhost")):
        raise ValueError(invalid)
    return parsed.geturl()


def prepare_destination(folder):
    path = Path(folder).expanduser().absolute()
    try:
        path.mkdir(parents=True, exist_ok=True)
        # Never truncate a user's file to test write access.
        with tempfile.NamedTemporaryFile(dir=path, prefix=".ytd-"):
            pass
    except OSError as exc:
        raise ValueError(f"Cannot write to {path}. Choose another folder.\n{exc}") from exc
    return path


def download_options(folder, quality, audio, playlist, ffmpeg):
    if audio and not ffmpeg:
        raise RuntimeError("MP3 conversion requires FFmpeg and FFprobe. Install both on PATH "
                           "or reinstall the standalone app and try again.")
    # Keep user paths out of yt-dlp's template parser. Limit UTF-8 bytes so
    # multi-byte titles leave room for stream identifiers and .part suffixes.
    directory = str(folder)
    if os.name == "nt":
        directory = directory.replace("%", "%%").replace("$", "$$")
    if os.path.expandvars(directory.strip()) != str(folder):
        raise ValueError("Choose a folder without environment variables or trailing spaces.")
    name = "%(title).135B [%(id).40B]"
    if audio:
        # Never use a previous video as a disposable conversion input.
        name += " (audio)"
    else:
        name += " %(height&{}p|video)s"
    opts = {
        **runtime_options(),
        "paths": {"home": directory},
        "outtmpl": name + ".%(ext)s",
        "noplaylist": not playlist,
        "windowsfilenames": os.name == "nt",
        "overwrites": False,
        "continuedl": True,
        "skip_unavailable_fragments": False,
        "retries": 5,
        "fragment_retries": 5,
        "file_access_retries": 5,
        "socket_timeout": 30,
        "color": {"stdout": "never", "stderr": "never"},
    }
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    if audio:
        opts["format_sort"] = ["channels:2"]
        opts.update(format="bestaudio/best", final_ext="mp3", postprocessors=[{
            "key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192",
        }])
    else:
        # Prefer broadly playable codecs at the chosen resolution.
        opts["format_sort"] = ["res", "codec:h264:aac", "channels:2"]
        # Accept unknown heights for direct media links, never exceed a known cap.
        combined = f"best[height<=?{quality}]"
        if ffmpeg:
            opts.update(format=f"bestvideo[height<={quality}]+bestaudio/{combined}",
                        merge_output_format="mp4")
        else:
            opts["format"] = f"{combined}[ext=mp4]/{combined}"
    return opts


def download(url, folder, quality, audio, playlist, *, status=None, progress=None, cancelled=None):
    url = normalize_url(url)
    if cancelled and cancelled():
        raise InterruptedError("Download cancelled.")
    folder = prepare_destination(folder)
    ffmpeg = download_ffmpeg_if_missing(status)
    if cancelled and cancelled():
        raise InterruptedError("Download cancelled.")
    opts = download_options(folder, quality, audio, playlist, ffmpeg)
    completed = []

    def record(path):
        file = Path(path)
        if not file.is_file() or not file.stat().st_size:
            raise RuntimeError("No usable output file was saved.")
        if audio and file.suffix.lower() != ".mp3":
            raise RuntimeError("Audio conversion did not produce an MP3 file.")
        completed.append(file)

    opts["post_hooks"] = [record]
    if progress:
        opts.update(progress_hooks=[progress], quiet=True, no_warnings=True, noprogress=True)
    from yt_dlp import YoutubeDL

    if cancelled and cancelled():
        raise InterruptedError("Download cancelled.")
    if status:
        status("Connecting and checking available formats...")
    with YoutubeDL(opts) as ydl:
        result = ydl.download([url])
    if result or not completed:
        raise RuntimeError("Download incomplete. Check the link, requested quality and available disk space.")
    return completed[-1]
