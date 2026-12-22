"""Build a standalone Windows or Linux application with PyInstaller."""

import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path


def build():
    os.chdir(Path(__file__).resolve().parent)
    windows = sys.platform == "win32"
    suffix = ".exe" if windows else ""
    if not importlib.util.find_spec("yt_dlp_ejs"):
        sys.exit("Install yt-dlp[default] to include YouTube challenge scripts.")

    cmd = [
        sys.executable, "-m", "PyInstaller", "--name", "ytd", "--noupx",
        "--collect-all", "customtkinter", "--collect-all", "yt_dlp_ejs",
        "--hidden-import", "darkdetect",
        f"--add-data=assets/ytd_icon.png{os.pathsep}assets",
    ]
    if windows:
        cmd += [
            "--noconsole", "--icon", "assets/ytd_icon.ico",
            f"--add-data=assets/ytd_icon.ico{os.pathsep}assets",
        ]

    for tool in ("ffmpeg", "ffprobe", "node"):
        name = tool + suffix
        path = Path("assets", name)
        if not path.is_file():
            system_path = shutil.which(name)
            if not system_path:
                sys.exit(f"Missing {name} in assets/ or PATH")
            path = Path(system_path).resolve()
        cmd.append(f"--add-binary={path}{os.pathsep}.")
    if windows:
        # Setup installs dependencies once. Keep the single-file asset for portable updates.
        subprocess.run([*cmd, "--onedir", "--noconfirm", "--distpath", "build/installed",
                        "--workpath", "build/setup-work", "ytd/cli.py"], check=True)
    subprocess.run([*cmd, "--onefile", "ytd/cli.py"], check=True)
    executable = Path("dist", "ytd" + suffix)
    with executable.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    Path(str(executable) + ".sha256").write_text(digest, encoding="ascii")


if __name__ == "__main__":
    build()
