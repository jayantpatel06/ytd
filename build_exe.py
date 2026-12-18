"""Build a standalone Windows or Linux application with PyInstaller."""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys


def build():
    windows = sys.platform == "win32"
    suffix = ".exe" if windows else ""
    if not importlib.util.find_spec("yt_dlp_ejs"):
        sys.exit("Install yt-dlp[default] to include YouTube challenge scripts.")

    cmd = [
        sys.executable, "-m", "PyInstaller", "--onefile", "--name", "ytd",
        "--collect-all", "customtkinter", "--collect-all", "yt_dlp_ejs",
        "--hidden-import", "darkdetect",
        f"--add-data=assets/ytd_icon.png{os.pathsep}assets",
    ]
    if windows:
        cmd += [
            "--noconsole", "--icon", "assets/ytd_icon.ico",
            f"--add-data=assets/ytd_icon.ico{os.pathsep}assets",
            "--hidden-import", "win32com.client", "--hidden-import", "pythoncom",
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
    subprocess.run([*cmd, "ytd/cli.py"], check=True)


if __name__ == "__main__":
    build()
